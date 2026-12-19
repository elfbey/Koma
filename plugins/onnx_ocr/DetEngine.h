#pragma once

#include <QImage>
#include <QRectF>
#include <QString>
#include <QVector>

#include <memory>
#include <mutex>
#include <vector>

#include "OnnxRuntime.h"

namespace et {

/// Detección de cajas de texto con el modelo DB de PP-OCR.
///
/// Devuelve rectángulos en píxeles de la imagen original. A diferencia de una
/// proyección de tinta, funciona sobre fotografías, bocadillos y fondos con
/// iluminación desigual.
class DetEngine
{
public:
    void setPaths(const QString &runtimeDll, const QString &modelPath);
    bool ensureLoaded(QString *error);

    /// Detecta las cajas de texto. Si se pasa `angles`, recibe la inclinación
    /// de cada caja en grados, con la convención de `QTransform::rotate`: es
    /// lo que hay que girar el recorte para dejar la línea horizontal. 0 en las
    /// cajas sin dirección fiable.
    QVector<QRectF> detect(const QImage &image, QVector<double> *angles = nullptr);

    /// Detecta una ventana pequeña, ya enderezada, sin la ampliación grande de
    /// las páginas: `scale` permite duplicarla, que es lo que separa las líneas
    /// de un rótulo girado. `angles` recibe la inclinación de cada caja, como
    /// en `detect`.
    QVector<QRectF> detectPlain(const QImage &image, double scale = 1.0,
                                QVector<double> *angles = nullptr);

    /// Detecta texto girado 90°: la imagen se gira, se detecta como si fuera
    /// horizontal y las cajas vuelven a las coordenadas originales. Es la vía
    /// para las columnas verticales del japonés y el chino.
    QVector<QRectF> detectRotated(const QImage &image);

private:
    /// Detecta dentro de una baldosa y devuelve cajas en coordenadas de esa baldosa.
    /// `targetSide` es el lado al que se amplía la baldosa antes de inferir. La
    /// sesión se pasa para poder repartir baldosas entre varias a la vez.
    QVector<QRectF> detectTile(OnnxRunner &session, const QImage &tile, int targetSide,
                               QVector<double> *angles, double threshold);

    /// Crea (una sola vez) las sesiones extra para detectar baldosas en
    /// paralelo. Devuelve false si no se pueden cargar.
    bool ensurePool(int count);

    /// Recorre la imagen por baldosas solapadas y devuelve cajas en píxeles de
    /// la imagen original, ampliando cada baldosa hasta `targetSide`.
    QVector<QRectF> detectTiles(const QImage &image, int targetSide, QVector<double> *angles,
                                double threshold = 0.0);

    /// Detecta sobre la imagen completa sin recortarla en baldosas.
    QVector<QRectF> detectFull(const QImage &image, QVector<double> *angles);

    /// Para páginas enormes: detecta sobre una vista general reducida y
    /// devuelve las cajas en coordenadas de la imagen original. Evita recorrer
    /// decenas de baldosas de dibujo donde no hay texto.
    QVector<QRectF> detectOverview(const QImage &image, QVector<double> *angles);

    /// Afina a resolución completa solo las zonas donde la vista general vio
    /// texto. Así el detalle fino se calcula en unas pocas ventanas y no en
    /// toda la página.
    QVector<QRectF> refineOverviewRegions(const QImage &image, const QVector<QRectF> &regions,
                                         const QVector<double> &regionAngles,
                                         QVector<double> *angles);

    OnnxRunner m_session;
    /// Sesiones adicionales, una por hilo de detección. Cada sesión de ONNX no
    /// se puede usar desde dos hilos a la vez, así que se reparte el trabajo.
    std::vector<std::unique_ptr<OnnxRunner>> m_pool;
    std::mutex m_poolMutex;
    QString m_runtimePath;
    QString m_modelPath;
    QString m_error;
};

} // namespace et
