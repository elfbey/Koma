#pragma once

#include <QImage>
#include <QString>

namespace et {

/// Clave de caché de una detección OCR.
///
/// Cubre las cuatro dimensiones que invalidan un resultado: el contenido de la
/// imagen (píxeles, tamaño y formato), el idioma, los modelos del directorio
/// indicado (tamaño y fecha) y la versión del pipeline. Es una función libre
/// para poder probar cada dimensión por separado sin tocar los modelos reales.
QString ocrCacheKey(const QImage &image, const QString &language,
                    const QString &modelsDirectory, int pipelineVersion,
                    int alternatives = 1);

} // namespace et
