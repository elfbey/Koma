#include "RegionSegmenterPlugin.h"

#include "core/LineDetector.h"

namespace et {

OcrResponse RegionSegmenterPlugin::detect(const OcrRequest &request)
{
    OcrResponse response;
    response.engine = id();

    if (request.image.isNull()) {
        response.error = tr("No hay imagen para analizar.");
        return response;
    }

    auto report = [&request](const QString &stage, int step, int total) {
        return !request.control || request.control->reportProgress(stage, step, total);
    };
    auto cancelledResponse = [&response] {
        response.cancelled = true;
        response.ok = false;
        response.regions.clear();
        return response;
    };
    if (request.control && request.control->isCancelled())
        return cancelledResponse();

    if (!report(tr("Detectando regiones"), 0, 1))
        return cancelledResponse();
    const QVector<DetectedLine> lines = detectTextLines(request.image);
    if (!report(tr("Detectando regiones"), 1, 1))
        return cancelledResponse();
    if (lines.isEmpty()) {
        response.ok = true;
        response.warnings.append(tr("No se encontraron regiones de texto con contraste suficiente."));
        return response;
    }

    for (int index = 0; index < lines.size(); ++index) {
        if (!report(tr("Preparando regiones"), index, lines.size()))
            return cancelledResponse();
        const DetectedLine &line = lines.at(index);
        DetectedRegion region;
        region.rect = line.rect;
        region.polygon = rectToPolygon(line.rect);
        region.confidence = -1.0;
        response.regions.append(region);
    }

    response.ok = true;
    response.warnings.append(
        tr("Este detector solo localiza regiones: transcribe el texto manualmente."));
    return response;
}

} // namespace et
