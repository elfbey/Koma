#pragma once

#include <QObject>

#include "core/Document.h"
#include "core/PluginInterfaces.h"

namespace et {

/// Genera el informe TXT UTF-8 con textos, traducciones y coordenadas.
class TxtExporterPlugin : public QObject, public ITextExporter
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID "org.editortrad.ITextExporter/1" FILE "plugin.json")
    Q_INTERFACES(et::ITextExporter)

public:
    QString id() const override { return QStringLiteral("txt"); }
    QString displayName() const override { return tr("Texto plano (.txt)"); }
    QString fileExtension() const override { return QStringLiteral("txt"); }
    ExportResponse build(const ExportRequest &request) override;
};

} // namespace et
