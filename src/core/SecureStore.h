#pragma once

#include <QString>

namespace et::secure {

/// Guarda secretos con la protección del sistema operativo (DPAPI en Windows)
/// dentro de la configuración de la aplicación. Nunca se escriben en el
/// proyecto, en las exportaciones ni en los registros.
bool saveSecret(const QString &key, const QString &value);

/// Devuelve el secreto guardado o una cadena vacía si no existe. Si encuentra
/// una clave antigua guardada en claro, la migra y borra el valor legible.
QString loadSecret(const QString &key);

void removeSecret(const QString &key);

} // namespace et::secure
