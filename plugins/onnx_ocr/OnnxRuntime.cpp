#include "OnnxRuntime.h"

#include "OrtCompat.h"

#include <QDir>
#include <QLibrary>
#include <QObject>

#include <algorithm>
#include <mutex>
#include <string>

namespace et {
namespace {

using OrtGetApiBaseFn = const OrtApiBase *(ORT_API_CALL *)(void);

struct RuntimeHandle {
    QLibrary *library = nullptr;
    const OrtApi *api = nullptr;
    OrtEnv *env = nullptr;
    QString error;
    std::mutex mutex;
};

RuntimeHandle &runtime()
{
    static RuntimeHandle handle;
    return handle;
}

QString takeStatus(const OrtApi *api, OrtStatus *status)
{
    if (!status)
        return {};
    const QString message = QString::fromUtf8(api->GetErrorMessage(status));
    api->ReleaseStatus(status);
    return message;
}

} // namespace

OnnxRunner::~OnnxRunner()
{
    release();
}

void OnnxRunner::release()
{
    auto *api = static_cast<const OrtApi *>(m_api);
    if (api) {
        if (m_allocator) {
            // Liberar memoria de la sesión no admite recuperación; se descarta
            // el estado de forma explícita para no silenciar un fallo real.
            if (m_inputName) {
                const OrtStatusPtr ignored =
                    api->AllocatorFree(static_cast<OrtAllocator *>(m_allocator), m_inputName);
                (void)ignored;
            }
            if (m_outputName) {
                const OrtStatusPtr ignored =
                    api->AllocatorFree(static_cast<OrtAllocator *>(m_allocator), m_outputName);
                (void)ignored;
            }
        }
        if (m_session)
            api->ReleaseSession(static_cast<OrtSession *>(m_session));
        if (m_options)
            api->ReleaseSessionOptions(static_cast<OrtSessionOptions *>(m_options));
    }
    m_api = nullptr;
    m_session = nullptr;
    m_options = nullptr;
    m_allocator = nullptr;
    m_inputName = nullptr;
    m_outputName = nullptr;
}

bool OnnxRunner::load(const QString &runtimeDll, const QString &modelPath, QString *error,
                      int intraThreads)
{
    if (m_session)
        return true;
    if (!m_error.isEmpty()) {
        if (error)
            *error = m_error;
        return false;
    }

    auto fail = [this, error](const QString &message) {
        m_error = message;
        if (error)
            *error = message;
        return false;
    };

    RuntimeHandle &handle = runtime();
    std::lock_guard<std::mutex> lock(handle.mutex);

    if (!handle.api) {
        if (!handle.error.isEmpty())
            return fail(handle.error);

        handle.library = new QLibrary(runtimeDll);
        if (!handle.library->load())
            return fail(QObject::tr("No se pudo cargar onnxruntime.dll: %1").arg(handle.library->errorString()));

        auto getApiBase = reinterpret_cast<OrtGetApiBaseFn>(handle.library->resolve("OrtGetApiBase"));
        if (!getApiBase)
            return fail(QObject::tr("onnxruntime.dll no expone OrtGetApiBase."));

        const OrtApi *api = getApiBase()->GetApi(ORT_API_VERSION);
        if (!api)
            return fail(QObject::tr("onnxruntime.dll no admite la API %1.").arg(ORT_API_VERSION));

        if (QString message =
                takeStatus(api, api->CreateEnv(ORT_LOGGING_LEVEL_WARNING, "Koma", &handle.env));
            !message.isEmpty())
            return fail(QObject::tr("No se pudo crear el entorno ONNX: %1").arg(message));

        handle.api = api;
    }

    const OrtApi *api = handle.api;
    m_api = const_cast<OrtApi *>(api);

    if (QString message = takeStatus(api, api->CreateSessionOptions(reinterpret_cast<OrtSessionOptions **>(&m_options)));
        !message.isEmpty())
        return fail(QObject::tr("No se pudieron crear las opciones de sesión: %1").arg(message));

    auto *options = static_cast<OrtSessionOptions *>(m_options);
    const int threads = std::clamp(intraThreads, 1, 8);
    if (QString message = takeStatus(api, api->SetIntraOpNumThreads(options, threads));
        !message.isEmpty())
        return fail(QObject::tr("No se pudo fijar los hilos de inferencia: %1").arg(message));
    if (QString message =
            takeStatus(api, api->SetSessionGraphOptimizationLevel(options, ORT_ENABLE_ALL));
        !message.isEmpty())
        return fail(QObject::tr("No se pudo activar la optimización del grafo: %1").arg(message));

    // GPU opcional: si el runtime instalado incluye DirectML se usa el primer
    // dispositivo, y si no está (el paquete normal es solo CPU) se sigue sin
    // avisar de error: es una mejora, no un requisito.
    using DmlAppendFn = OrtStatus *(ORT_API_CALL *)(OrtSessionOptions *, int);
    if (auto *append = reinterpret_cast<DmlAppendFn>(
            QLibrary::resolve(runtimeDll, "OrtSessionOptionsAppendExecutionProvider_DML"))) {
        const OrtStatusPtr dmlStatus = append(options, 0);
        if (dmlStatus)
            api->ReleaseStatus(dmlStatus);
    }

#ifdef _WIN32
    const std::wstring wideModel = QDir::toNativeSeparators(modelPath).toStdWString();
    const ORTCHAR_T *path = wideModel.c_str();
#else
    const QByteArray utf8Model = modelPath.toUtf8();
    const ORTCHAR_T *path = utf8Model.constData();
#endif

    if (QString message = takeStatus(
            api, api->CreateSession(handle.env, path, options, reinterpret_cast<OrtSession **>(&m_session)));
        !message.isEmpty())
        return fail(QObject::tr("No se pudo abrir el modelo «%1»: %2")
                        .arg(QDir::toNativeSeparators(modelPath), message));

    if (QString message = takeStatus(
            api, api->GetAllocatorWithDefaultOptions(reinterpret_cast<OrtAllocator **>(&m_allocator)));
        !message.isEmpty())
        return fail(QObject::tr("No se pudo obtener el asignador de ONNX: %1").arg(message));

    auto *allocator = static_cast<OrtAllocator *>(m_allocator);
    if (QString message = takeStatus(
            api, api->SessionGetInputName(static_cast<OrtSession *>(m_session), 0, allocator, &m_inputName));
        !message.isEmpty())
        return fail(QObject::tr("No se pudo leer la entrada del modelo: %1").arg(message));

    if (QString message = takeStatus(
            api, api->SessionGetOutputName(static_cast<OrtSession *>(m_session), 0, allocator, &m_outputName));
        !message.isEmpty())
        return fail(QObject::tr("No se pudo leer la salida del modelo: %1").arg(message));

    return true;
}

QString OnnxRunner::modelMetadata(const QString &key)
{
    auto *api = static_cast<const OrtApi *>(m_api);
    if (!api || !m_session || !m_allocator)
        return {};
    auto *allocator = static_cast<OrtAllocator *>(m_allocator);

    OrtModelMetadata *metadata = nullptr;
    if (!takeStatus(api, api->SessionGetModelMetadata(static_cast<OrtSession *>(m_session), &metadata)).isEmpty())
        return {};

    const QByteArray keyUtf8 = key.toUtf8();
    char *value = nullptr;
    const QString error =
        takeStatus(api, api->ModelMetadataLookupCustomMetadataMap(metadata, allocator, keyUtf8.constData(), &value));
    QString result;
    if (error.isEmpty() && value) {
        result = QString::fromUtf8(value);
        const OrtStatusPtr ignored = api->AllocatorFree(allocator, value);
        (void)ignored;
    }
    api->ReleaseModelMetadata(metadata);
    return result;
}

bool OnnxRunner::run(const std::vector<float> &input, const std::vector<int64_t> &shape,
                     std::vector<float> *output, std::vector<int64_t> *outputShape, QString *error)
{
    auto *api = static_cast<const OrtApi *>(m_api);
    if (!api || !m_session) {
        if (error)
            *error = QObject::tr("La sesión ONNX no está cargada.");
        return false;
    }

    auto fail = [error](const QString &message) {
        if (error)
            *error = message;
        return false;
    };

    OrtMemoryInfo *memoryInfo = nullptr;
    if (QString message = takeStatus(
            api, api->CreateCpuMemoryInfo(OrtArenaAllocator, OrtMemTypeDefault, &memoryInfo));
        !message.isEmpty())
        return fail(message);

    OrtValue *inputTensor = nullptr;
    if (QString message = takeStatus(
            api, api->CreateTensorWithDataAsOrtValue(
                     memoryInfo, const_cast<float *>(input.data()), input.size() * sizeof(float), shape.data(),
                     shape.size(), ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT, &inputTensor));
        !message.isEmpty()) {
        api->ReleaseMemoryInfo(memoryInfo);
        return fail(message);
    }

    const char *inputNames[1] = {m_inputName};
    const char *outputNames[1] = {m_outputName};
    OrtValue *outputTensor = nullptr;
    const QString runError = takeStatus(
        api, api->Run(static_cast<OrtSession *>(m_session), nullptr, inputNames, &inputTensor, 1, outputNames,
                      1, &outputTensor));

    api->ReleaseValue(inputTensor);
    api->ReleaseMemoryInfo(memoryInfo);

    if (!runError.isEmpty())
        return fail(QObject::tr("La inferencia falló: %1").arg(runError));

    OrtTensorTypeAndShapeInfo *shapeInfo = nullptr;
    QString infoError = takeStatus(api, api->GetTensorTypeAndShape(outputTensor, &shapeInfo));
    size_t dimensionCount = 0;
    if (infoError.isEmpty())
        infoError = takeStatus(api, api->GetDimensionsCount(shapeInfo, &dimensionCount));
    if (infoError.isEmpty())
        outputShape->assign(dimensionCount, 0);

    std::vector<int64_t> dimensions(dimensionCount);
    if (infoError.isEmpty() && dimensionCount > 0)
        infoError = takeStatus(api, api->GetDimensions(shapeInfo, dimensions.data(), dimensionCount));
    if (infoError.isEmpty())
        *outputShape = dimensions;

    float *values = nullptr;
    if (infoError.isEmpty())
        infoError = takeStatus(api, api->GetTensorMutableData(outputTensor, reinterpret_cast<void **>(&values)));

    if (!infoError.isEmpty() || !values) {
        if (shapeInfo)
            api->ReleaseTensorTypeAndShapeInfo(shapeInfo);
        api->ReleaseValue(outputTensor);
        return fail(infoError.isEmpty() ? QObject::tr("Salida inválida del modelo.") : infoError);
    }

    size_t elementCount = 1;
    for (const int64_t dimension : dimensions)
        elementCount *= static_cast<size_t>(std::max<int64_t>(dimension, 0));
    output->assign(values, values + elementCount);

    api->ReleaseTensorTypeAndShapeInfo(shapeInfo);
    api->ReleaseValue(outputTensor);
    return true;
}

} // namespace et
