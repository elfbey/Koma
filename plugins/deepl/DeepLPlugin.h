#pragma once

#include <QObject>

#include "core/PluginInterfaces.h"

namespace et {

/// Traducción con el endpoint público que usa la extensión de DeepL
/// (`oneshot-free`). No usa clave de API: es un endpoint no oficial.
class DeepLPlugin : public QObject, public ITranslationProvider
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "org.editortrad.ITranslationProvider/1" FILE "plugin.json")
    Q_INTERFACES(et::ITranslationProvider)

public:
    QString id() const override { return QStringLiteral("deepl-free"); }
    QString displayName() const override { return QStringLiteral("DeepL (free)"); }
    QStringList languages() const override;
    QVariantMap defaultConfig() const override { return {}; }

    TranslationResponse translate(const TranslationRequest &request) override;
};

} // namespace et
