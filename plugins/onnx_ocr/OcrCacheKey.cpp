#include "OcrCacheKey.h"

#include <QByteArrayView>
#include <QCryptographicHash>
#include <QFileInfo>

namespace et {
namespace {

/// Huella barata de un modelo: tamaño y fecha. Sustituir el archivo cambia la
/// clave sin necesidad de leer megabytes.
QString modelStamp(const QString &path)
{
    const QFileInfo info(path);
    if (!info.exists())
        return QStringLiteral("none");
    return QString::number(info.size()) + QLatin1Char('@')
           + QString::number(info.lastModified().toMSecsSinceEpoch());
}

} // namespace

QString ocrCacheKey(const QImage &image, const QString &language,
                    const QString &modelsDirectory, int pipelineVersion, int alternatives)
{
    QCryptographicHash hash(QCryptographicHash::Sha1);
    hash.addData(QByteArray::number(image.width()));
    hash.addData(QByteArray::number(image.height()));
    hash.addData(QByteArray::number(image.format()));
    // Se recorren las líneas por el relleno interno de QImage: hashear el búfer
    // completo incluiría bytes sin usar y daría claves distintas para la misma
    // imagen según cómo se construyera.
    for (int y = 0; y < image.height(); ++y) {
        hash.addData(QByteArrayView(reinterpret_cast<const char *>(image.constScanLine(y)),
                                    static_cast<qsizetype>(image.bytesPerLine())));
    }
    hash.addData(language.toUtf8());
    hash.addData(QByteArray::number(pipelineVersion));
    hash.addData(QByteArray::number(alternatives));

    for (const QString &name : {QStringLiteral("det.onnx"), QStringLiteral("rec.onnx"),
                                QStringLiteral("ppocr_keys_v1.txt"),
                                QStringLiteral("cjk_rec.onnx"),
                                QStringLiteral("ppocrv5_dict.txt"),
                                QStringLiteral("latin_rec.onnx"),
                                QStringLiteral("en_rec.onnx"),
                                QStringLiteral("korean_rec.onnx"),
                                QStringLiteral("ppocrv5_korean_dict.txt"),
                                QStringLiteral("eslav_rec.onnx"),
                                QStringLiteral("ppocrv5_eslav_dict.txt")}) {
        hash.addData(modelStamp(modelsDirectory + QLatin1Char('/') + name).toUtf8());
    }
    return QString::fromLatin1(hash.result().toHex());
}

} // namespace et
