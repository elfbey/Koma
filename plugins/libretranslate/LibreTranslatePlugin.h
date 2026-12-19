#pragma once

#include <QObject>

#include "core/PluginInterfaces.h"

namespace et {

/// Traducción mediante un servidor compatible con LibreTranslate.
///
/// El endpoint se configura en Ajustes; no hay credenciales en el proyecto.
class LibreTranslatePlugin : public QObject, public ITranslationProvider
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "org.editortrad.ITranslationProvider/1" FILE "plugin.json")
    Q_INTERFACES(et::ITranslationProvider)

public:
    QString id() const override { return QStringLiteral("libretranslate"); }
    QString displayName() const override { return tr("LibreTranslate (HTTP)"); }
    QStringList languages() const override;
    QVariantMap defaultConfig() const override;

    TranslationResponse translate(const TranslationRequest &request) override;
};

} // namespace et
