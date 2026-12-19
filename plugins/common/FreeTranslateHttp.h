#pragma once

#include <QByteArray>
#include <QEventLoop>
#include <QList>
#include <QNetworkAccessManager>
#include <QNetworkReply>
#include <QNetworkRequest>
#include <QPair>
#include <QString>
#include <QTimer>
#include <QUrl>

namespace et {
namespace freetranslate {

/// Petición HTTP bloqueante para los motores sin clave de API. Devuelve el
/// cuerpo de la respuesta y deja el código HTTP en `status`.
inline QByteArray request(const QUrl &url, bool useGet, const QByteArray &body,
                          const QList<QPair<QByteArray, QByteArray>> &headers, int timeoutMs,
                          int *status)
{
    QNetworkAccessManager manager;
    QNetworkRequest networkRequest(url);
    for (const auto &header : headers)
        networkRequest.setRawHeader(header.first, header.second);

    QNetworkReply *reply = useGet ? manager.get(networkRequest)
                                  : manager.post(networkRequest, body);

    QEventLoop loop;
    QTimer timer;
    timer.setSingleShot(true);
    QObject::connect(&timer, &QTimer::timeout, &loop, &QEventLoop::quit);
    QObject::connect(reply, &QNetworkReply::finished, &loop, &QEventLoop::quit);
    timer.start(timeoutMs);
    if (!reply->isFinished())
        loop.exec();

    QByteArray data;
    int code = 0;
    if (!reply->isFinished()) {
        reply->abort();
    } else {
        code = reply->attribute(QNetworkRequest::HttpStatusCodeAttribute).toInt();
        data = reply->readAll();
    }
    reply->deleteLater();
    if (status)
        *status = code;
    return data;
}

/// Narrador común: primeras letras del cuerpo, para el mensaje de error.
inline QString bodySummary(const QByteArray &body)
{
    const QString text = QString::fromUtf8(body.left(200)).simplified();
    return text.isEmpty() ? QStringLiteral("(respuesta vacía)") : text;
}

} // namespace freetranslate
} // namespace et
