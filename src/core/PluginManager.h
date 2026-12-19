#pragma once

#include <QObject>
#include <QString>
#include <QStringList>
#include <QVector>

#include "core/PluginInterfaces.h"

class QPluginLoader;

namespace et {

/// Descubre y mantiene cargados los plugins nativos de una carpeta.
///
/// Los plugins se ejecutan en el proceso de la aplicación: no están aislados.
/// Por eso solo se cargan los que acompañan a la aplicación o los revisados
/// explícitamente; no hay descarga ni instalación automática.
class PluginManager : public QObject
{
    Q_OBJECT
public:
    explicit PluginManager(QObject *parent = nullptr);
    ~PluginManager() override;

    void loadFromDirectory(const QString &directory);

    QStringList diagnostics() const { return m_diagnostics; }
    QString pluginDirectory() const { return m_directory; }

    QVector<IOcrProvider *> ocrProviders() const { return m_ocrProviders; }
    QVector<ITranslationProvider *> translationProviders() const { return m_translationProviders; }
    QVector<IFontMatcher *> fontMatchers() const { return m_fontMatchers; }
    QVector<ITextExporter *> exporters() const { return m_exporters; }

    IOcrProvider *ocrProvider(const QString &id) const;
    ITranslationProvider *translationProvider(const QString &id) const;
    IFontMatcher *fontMatcher(const QString &id) const;
    ITextExporter *exporter(const QString &id) const;

private:
    void releaseAll();

    QString m_directory;
    QStringList m_diagnostics;
    QVector<QPluginLoader *> m_loaders;
    QVector<IOcrProvider *> m_ocrProviders;
    QVector<ITranslationProvider *> m_translationProviders;
    QVector<IFontMatcher *> m_fontMatchers;
    QVector<ITextExporter *> m_exporters;
};

} // namespace et
