#pragma once

#include <QString>
#include <cstdint>
#include <vector>

namespace et {

/// Sesión de inferencia sobre ONNX Runtime (API C).
///
/// onnxruntime.dll se carga una sola vez por proceso con QLibrary, así que el
/// proyecto no necesita enlazar la biblioteca de importación ni usar MSVC.
class OnnxRunner
{
public:
    OnnxRunner() = default;
    ~OnnxRunner();

    OnnxRunner(const OnnxRunner &) = delete;
    OnnxRunner &operator=(const OnnxRunner &) = delete;

    /// `intraThreads` es el número de hilos de una inferencia. El detector
    /// trabaja con imágenes grandes y gana con más; el reconocedor, con
    /// recortes pequeños, pierde por el coste de coordinar hilos.
    bool load(const QString &runtimeDll, const QString &modelPath, QString *error,
              int intraThreads = 2);

    /// Ejecuta el modelo con un único tensor de entrada float32.
    bool run(const std::vector<float> &input, const std::vector<int64_t> &shape,
             std::vector<float> *output, std::vector<int64_t> *outputShape, QString *error);

    bool isLoaded() const { return m_session != nullptr; }

    /// Lee una entrada de los metadatos del modelo. Los modelos PP-OCRv5
    /// incluyen su diccionario de caracteres en la clave «character».
    QString modelMetadata(const QString &key);

private:
    void release();

    struct Env;
    void *m_api = nullptr;                 ///< const OrtApi*
    void *m_env = nullptr;                 ///< OrtEnv*
    void *m_options = nullptr;             ///< OrtSessionOptions*
    void *m_session = nullptr;             ///< OrtSession*
    void *m_allocator = nullptr;           ///< OrtAllocator*
    char *m_inputName = nullptr;
    char *m_outputName = nullptr;
    QString m_error;
};

} // namespace et
