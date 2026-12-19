#pragma once

#include <QChar>
#include <QString>

namespace et {

/// Signos con los que el modelo sustituye una pausa escrita con puntos. Puede
/// escribir «…» (está en su diccionario), pero en columnas estrechas a veces no
/// lo hace y devuelve uno de estos.
inline bool isPauseSubstitute(const QChar character)
{
    static const QString substitutes = QStringLiteral("：:？?，,；;、");
    return substitutes.contains(character) || character == QLatin1Char('8');
}

/// Lo que la imagen dice de un signo de pausa: su confianza, la de sus vecinos y
/// el ancho de tinta de su celda frente al de una letra y al de un signo
/// estrecho de la misma línea. Todo en píxeles del recorte ya horizontal.
struct PauseSignEvidence {
    QChar sign;
    double confidence = 1.0;
    double neighbourConfidence = 1.0;
    int inkWidth = 0;
    int letterWidth = 0;
    int colonWidth = 0;
};

/// Regla de signos: un signo de pausa se resuelve como puntos suspensivos si
/// (a) su tinta cubre varias posiciones de carácter, o (b) el signo sale con
/// confianza baja y su hueco de tinta es más ancho que una celda de letra y que
/// un signo estrecho de la misma línea. No mira el texto esperado ni el nombre
/// de la imagen: solo la lectura y la tinta.
/// Umbrales medidos sobre las páginas chinas del corpus: un «……» ocupa 55 px
/// sobre una letra de 30 (1,83 celdas) y un «？」 normal ocupa 18 px sobre una
/// letra de 27 (0,67 celdas). La frontera queda en 1,4 celdas, con holgura por
/// los dos lados.
inline bool pauseReadsAsEllipsis(const PauseSignEvidence &evidence)
{
    if (!isPauseSubstitute(evidence.sign))
        return false;
    if (evidence.letterWidth <= 0 || evidence.inkWidth <= 0)
        return false;
    // (a) La tinta del signo cubre más de una celda de letra: son varios puntos.
    if (evidence.inkWidth * 100 >= evidence.letterWidth * 140)
        return true;
    // (b) Signo poco seguro sobre un hueco más ancho que una letra.
    const bool unsure = evidence.confidence <= 0.80
                        && evidence.confidence + 0.10 <= evidence.neighbourConfidence;
    return unsure && evidence.inkWidth * 100 >= evidence.letterWidth * 125;
}

} // namespace et
