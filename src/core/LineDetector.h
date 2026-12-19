#pragma once

#include <QImage>
#include <QRectF>
#include <QVector>

namespace et {

struct DetectedLine {
    QRectF rect; ///< Píxeles de la imagen original.
};

/// Localiza líneas de texto mediante umbral de Otsu y proyección de tinta.
///
/// No reconoce caracteres: devuelve geometría para que un motor de OCR
/// recorte cada línea o para que el usuario transcriba a mano. Es
/// deliberadamente conservador: prefiere omitir una línea dudosa antes que
/// inventar regiones sobre una fotografía sin texto.
QVector<DetectedLine> detectTextLines(const QImage &image);

/// Intersección sobre unión de dos rectángulos (0 si no se tocan).
double intersectionOverlap(const QRectF &a, const QRectF &b);

} // namespace et
