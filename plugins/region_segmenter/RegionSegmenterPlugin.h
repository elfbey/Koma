#pragma once

#include <QObject>

#include "core/PluginInterfaces.h"

namespace et {

/// Detector de regiones de texto sin reconocimiento de caracteres.
///
/// Es el sustituto provisional del OCR basado en modelos: localiza líneas y
/// palabras para que puedas transcribir a mano sobre coordenadas correctas.
/// No adivina el texto ni su tipografía.
class RegionSegmenterPlugin : public QObject, public IOcrProvider
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "org.editortrad.IOcrProvider/1" FILE "plugin.json")
    Q_INTERFACES(et::IOcrProvider)

public:
    QString id() const override { return QStringLiteral("region-segmenter"); }
    QString displayName() const override { return tr("Detector de regiones (sin OCR)"); }
    QStringList languages() const override { return {QStringLiteral("auto")}; }

    OcrResponse detect(const OcrRequest &request) override;
};

} // namespace et
