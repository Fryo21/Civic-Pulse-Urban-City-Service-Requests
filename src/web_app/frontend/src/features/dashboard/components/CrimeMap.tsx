import { useEffect, useRef } from "react";
import L from "leaflet";
import "leaflet.heat";

import "leaflet/dist/leaflet.css";

import type { CrimeLocation } from "../types/dashboard";

const FOCUS_ZOOM = 15;
const ENGLAND_CENTRE: L.LatLngTuple = [52.8, -1.5];
const ENGLAND_ZOOM = 6;

interface CrimeMapProps {
  locations: CrimeLocation[];
  mapMode: "heatmap" | "points";
  /** The category currently selected in the hotspot filter ("all" means
   * every category is included in each point's aggregated count). */
  category: string;
  scopeKey: string;
  /** Location to fly to and highlight, e.g. when a "Top crime locations"
   * row is clicked. Passing a fresh location object re-triggers
   * the fly-to even if the map has since been panned elsewhere. */
  focusLocation: CrimeLocation | null;
}

export default function CrimeMap({
  locations,
  mapMode,
  category,
  scopeKey,
  focusLocation,
}: CrimeMapProps) {
  const mapContainer = useRef<HTMLDivElement | null>(null);
  const mapInstance = useRef<L.Map | null>(null);
  const visualLayer = useRef<L.Layer | null>(null);

  // Create map once
  useEffect(() => {
    if (!mapContainer.current || mapInstance.current) {
      return;
    }

    const map = L.map(mapContainer.current).setView(ENGLAND_CENTRE, ENGLAND_ZOOM);

    L.tileLayer(
      "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
      {
        attribution:
          '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      }
    ).addTo(map);

    mapInstance.current = map;

    return () => {
      map.remove();
      mapInstance.current = null;
      visualLayer.current = null;
    };
  }, []);

  // Change between points and heatmap
  useEffect(() => {
    const map = mapInstance.current;

    if (!map) {
      return;
    }

    // Remove previous visual layer
    if (visualLayer.current) {
      map.removeLayer(visualLayer.current);
      visualLayer.current = null;
    }

    if (locations.length === 0) return;

    const maxCount = locations.reduce((max, location) => Math.max(max, location.count), 0);
    if (maxCount <= 0) return;

    if (mapMode === "points") {
      const pointLayer = L.layerGroup();

      locations.forEach((location) => {
        const bubble = L.circleMarker(
          [location.latitude, location.longitude],
          {
            radius: Math.max(
              6,
              Math.min(6 + 14 * Math.sqrt(location.count / maxCount), 20)
            ),
            fillOpacity: 0.65,
            weight: 2,
          }
        );

        // Use textContent so names returned from the API are not interpreted as HTML.
        const popup = document.createElement("div");
        const title = document.createElement("strong");
        title.textContent = location.street;
        const detail = document.createElement("div");
        detail.textContent = `Category: ${category === "all" ? "All categories" : category}`;
        const count = document.createElement("div");
        count.textContent = `Recorded crimes: ${location.count.toLocaleString()}`;
        popup.append(title, detail, count);
        bubble.bindPopup(popup);

        bubble.addTo(pointLayer);
      });

      pointLayer.addTo(map);
      visualLayer.current = pointLayer;

      return;
    }

    // Heatmap
    const heatPoints: L.HeatLatLngTuple[] =
      locations.map((location) => [
        location.latitude,
        location.longitude,
        location.count / maxCount,
      ]);

    const heatLayer = L.heatLayer(heatPoints, {
      radius: 35,
      blur: 25,
      maxZoom: 14,
    });

    heatLayer.addTo(map);

    visualLayer.current = heatLayer;
  }, [locations, mapMode, category]);

  // Fit the active geographic selection once its points arrive.
  useEffect(() => {
    const map = mapInstance.current;
    if (!map) return;
    if (locations.length === 0) {
      map.setView(ENGLAND_CENTRE, ENGLAND_ZOOM);
      return;
    }
    map.fitBounds(L.latLngBounds(locations.map(point => [point.latitude, point.longitude] as L.LatLngTuple)), {
      padding: [24, 24],
      maxZoom: 12,
    });
  }, [scopeKey, locations]);

  // Fly to a location picked from the "Top crime locations" list.
  useEffect(() => {
    const map = mapInstance.current;

    if (!map || !focusLocation) {
      return;
    }

    map.flyTo(
      [focusLocation.latitude, focusLocation.longitude],
      FOCUS_ZOOM
    );
  }, [focusLocation]);

  return <div ref={mapContainer} className="crime-map" />;
}

