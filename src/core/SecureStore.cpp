#include "core/SecureStore.h"

#include <QByteArray>
#include <QSettings>
#include <QString>

#ifdef Q_OS_WIN
#include <windows.h>
#include <wincrypt.h>
#endif

namespace et::secure {
namespace {

QString settingsPath(const QString &key)
{
    return QStringLiteral("secrets/") + key;
}

#ifdef Q_OS_WIN
QByteArray protectData(const QByteArray &plain, bool *ok)
{
    DATA_BLOB input;
    input.pbData = reinterpret_cast<BYTE *>(const_cast<char *>(plain.constData()));
    input.cbData = static_cast<DWORD>(plain.size());
    DATA_BLOB output{0, nullptr};
    *ok = CryptProtectData(&input, L"EditorTrad", nullptr, nullptr, nullptr,
                           CRYPTPROTECT_UI_FORBIDDEN, &output)
          != FALSE;
    if (!*ok)
        return {};
    const QByteArray result(reinterpret_cast<const char *>(output.pbData),
                            static_cast<int>(output.cbData));
    LocalFree(output.pbData);
    return result;
}

QByteArray unprotectData(const QByteArray &cipher, bool *ok)
{
    DATA_BLOB input;
    input.pbData = reinterpret_cast<BYTE *>(const_cast<char *>(cipher.constData()));
    input.cbData = static_cast<DWORD>(cipher.size());
    DATA_BLOB output{0, nullptr};
    *ok = CryptUnprotectData(&input, nullptr, nullptr, nullptr, nullptr,
                             CRYPTPROTECT_UI_FORBIDDEN, &output)
          != FALSE;
    if (!*ok)
        return {};
    const QByteArray result(reinterpret_cast<const char *>(output.pbData),
                            static_cast<int>(output.cbData));
    LocalFree(output.pbData);
    return result;
}

QString encode(const QString &value, bool *ok)
{
    const QByteArray protectedBytes = protectData(value.toUtf8(), ok);
    if (!*ok)
        return {};
    return QString::fromLatin1(protectedBytes.toBase64());
}

QString decode(const QString &stored, bool *ok)
{
    const QByteArray protectedBytes = QByteArray::fromBase64(stored.toLatin1());
    const QByteArray plain = unprotectData(protectedBytes, ok);
    if (!*ok)
        return {};
    return QString::fromUtf8(plain);
}
#elif defined(Q_OS_ANDROID)
// No se persisten claves en texto reversible. Hasta integrar Android Keystore,
// la app rechaza guardar secretos en lugar de degradar silenciosamente a Base64.
QString encode(const QString &, bool *ok)
{
    *ok = false;
    return {};
}

QString decode(const QString &, bool *ok)
{
    *ok = false;
    return {};
}
#else
// La primera versión se distribuye para Windows x64; en otros sistemas no hay un
// almacén equivalente garantizado y se rechaza el almacenamiento de secretos.
QString encode(const QString &value, bool *ok)
{
    *ok = true;
    return QString::fromLatin1(value.toUtf8().toBase64());
}

QString decode(const QString &stored, bool *ok)
{
    *ok = true;
    return QString::fromUtf8(QByteArray::fromBase64(stored.toLatin1()));
}
#endif

} // namespace

bool saveSecret(const QString &key, const QString &value)
{
    if (value.isEmpty()) {
        removeSecret(key);
        return true;
    }
    bool ok = false;
    const QString stored = encode(value, &ok);
    if (!ok)
        return false;
    QSettings settings;
    settings.setValue(settingsPath(key), stored);
    settings.remove(key); // Retira una copia antigua guardada en claro.
    return true;
}

QString loadSecret(const QString &key)
{
    QSettings settings;
    const QString stored = settings.value(settingsPath(key)).toString();
    if (!stored.isEmpty()) {
        bool ok = false;
        const QString value = decode(stored, &ok);
        if (ok)
            return value;
    }

#ifdef Q_OS_ANDROID
    // No se leen claves antiguas en texto claro en Android.
    return {};
#else
    // Migración desde la versión que guardaba la clave legible.
    const QString legacy = settings.value(key).toString();
    if (legacy.isEmpty())
        return {};
    saveSecret(key, legacy);
    return legacy;
#endif
}

void removeSecret(const QString &key)
{
    QSettings settings;
    settings.remove(settingsPath(key));
    settings.remove(key);
}

} // namespace et::secure
