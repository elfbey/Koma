#include "core/PluginManager.h"

#include <QDir>
#include <QFileInfo>
#include <QPluginLoader>
#ifdef Q_OS_ANDROID
#include <QCoreApplication>
#include <QJniObject>
#endif

namespace et {

PluginManager::PluginManager(QObject *parent)
    : QObject(parent)
{
}

PluginManager::~PluginManager()
{
    releaseAll();
}

void PluginManager::releaseAll()
{
    m_ocrProviders.clear();
    m_translationProviders.clear();
    m_fontMatchers.clear();
    m_exporters.clear();
    for (QPluginLoader *loader : m_loaders) {
        loader->unload();
        delete loader;
    }
    m_loaders.clear();
}

void PluginManager::loadFromDirectory(const QString &directory)
{
    releaseAll();
    m_diagnostics.clear();
    m_directory = directory;

    QString pluginSearchDirectory = directory;
#ifdef Q_OS_ANDROID
    // Qt Android uygulamasındaki nativeLibraryDir, APK'ye eklenen .so
    // eklentilerinin kurulumdan sonra bulunduğu gerçek klasördür.
    const QJniObject context = QNativeInterface::QAndroidApplication::context();
    if (context.isValid()) {
        const QJniObject applicationInfo = context.callObjectMethod(
            "getApplicationInfo", "()Landroid/content/pm/ApplicationInfo;");
        const QString nativeLibraryDirectory = applicationInfo
            .getObjectField("nativeLibraryDir", "Ljava/lang/String;").toString();
        if (!nativeLibraryDirectory.isEmpty())
            pluginSearchDirectory = nativeLibraryDirectory;
    }
#endif
    m_directory = pluginSearchDirectory;

    QDir dir(pluginSearchDirectory);
    if (!dir.exists()) {
        m_diagnostics.append(tr("No existe la carpeta de plugins: %1").arg(directory));
        return;
    }

#ifdef Q_OS_ANDROID
    const QFileInfoList entries =
        dir.entryInfoList({QStringLiteral("libplugin_*.so")}, QDir::Files);
#else
    const QFileInfoList entries =
        dir.entryInfoList({QStringLiteral("*.dll"), QStringLiteral("*.so"), QStringLiteral("*.dylib")},
                          QDir::Files);
#endif
    for (const QFileInfo &entry : entries) {
        auto *loader = new QPluginLoader(entry.absoluteFilePath(), this);
        QObject *instance = loader->instance();
        if (!instance) {
            m_diagnostics.append(tr("Plugin no cargado (%1): %2").arg(entry.fileName(), loader->errorString()));
            delete loader;
            continue;
        }

        bool recognized = false;
        if (auto *ocr = qobject_cast<IOcrProvider *>(instance)) {
            m_ocrProviders.append(ocr);
            recognized = true;
        }
        if (auto *translation = qobject_cast<ITranslationProvider *>(instance)) {
            m_translationProviders.append(translation);
            recognized = true;
        }
        if (auto *fonts = qobject_cast<IFontMatcher *>(instance)) {
            m_fontMatchers.append(fonts);
            recognized = true;
        }
        if (auto *exporter = qobject_cast<ITextExporter *>(instance)) {
            m_exporters.append(exporter);
            recognized = true;
        }

        if (!recognized) {
            m_diagnostics.append(tr("Plugin sin contrato conocido: %1").arg(entry.fileName()));
            loader->unload();
            delete loader;
            continue;
        }
        m_loaders.append(loader);
    }
}

IOcrProvider *PluginManager::ocrProvider(const QString &id) const
{
    for (IOcrProvider *provider : m_ocrProviders) {
        if (provider->id() == id)
            return provider;
    }
    return nullptr;
}

ITranslationProvider *PluginManager::translationProvider(const QString &id) const
{
    for (ITranslationProvider *provider : m_translationProviders) {
        if (provider->id() == id)
            return provider;
    }
    return nullptr;
}

IFontMatcher *PluginManager::fontMatcher(const QString &id) const
{
    for (IFontMatcher *matcher : m_fontMatchers) {
        if (matcher->id() == id)
            return matcher;
    }
    return nullptr;
}

ITextExporter *PluginManager::exporter(const QString &id) const
{
    for (ITextExporter *exporter : m_exporters) {
        if (exporter->id() == id)
            return exporter;
    }
    return nullptr;
}

} // namespace et
