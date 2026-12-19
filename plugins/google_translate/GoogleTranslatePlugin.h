#pragma once

#include <QObject>

#include "core/PluginInterfaces.h"

namespace et {

/// Traducción con el endpoint público que usa la web de Google Translate
/// (`client=gtx`). No usa clave de API: es un endpoint no oficial, puede
/// cambiar sin aviso y tiene límites de uso.
class GoogleTranslatePlugin : public QObject, public ITranslationProvider
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "org.editortrad.ITranslationProvider/1" FILE "plugin.json")
    Q_INTERFACES(et::ITranslationProvider)

public:
    QString id() const override { return QStringLiteral("google-free"); }
    QString displayName() const override { return QStringLiteral("Google Translate (free)"); }
    QStringList languages() const override;
    QVariantMap defaultConfig() const override { return {}; }

    TranslationResponse translate(const TranslationRequest &request) override;
};

} // namespace et
