// MapLibre GL JS Controller for bhima-hydro-ews
window.BhimaMap = {
  map: null,
  markers: [],
  userMarker: null,

  init() {
    this.map = new maplibregl.Map({
      container: "map-container",
      style: {
        version: 8,
        sources: {
          "osm-tiles": {
            type: "raster",
            tiles: [
              "https://a.tile.openstreetmap.org/{z}/{x}/{y}.png",
              "https://b.tile.openstreetmap.org/{z}/{x}/{y}.png",
              "https://c.tile.openstreetmap.org/{z}/{x}/{y}.png"
            ],
            tileSize: 256,
            attribution: "&copy; OpenStreetMap Contributors"
          }
        },
        layers: [
          {
            id: "osm-layer",
            type: "raster",
            source: "osm-tiles",
            minzoom: 0,
            maxzoom: 19,
            paint: {
              "raster-saturation": -0.85,
              "raster-brightness-max": 0.42,
              "raster-brightness-min": 0.05,
              "raster-contrast": 0.25
            }
          }
        ]
      },
      center: [75.25, 17.84], // Centered on Ujani-Pandharpur meandering corridor
      zoom: 8.7
    });

    this.map.addControl(new maplibregl.NavigationControl(), "top-right");

    this.map.on("load", () => {
      this.addReferenceStations();
      if (window.pendingGeoJSON) {
        this.updateCorridorLayer(window.pendingGeoJSON);
      }
    });
  },

  addReferenceStations() {
    const stations = [
      { name: "Ujani Dam Spillway (41 Gates)", coords: [75.1200, 18.0739], color: "#38bdf8" },
      { name: "Daund CWC Inflow Gauge", coords: [74.5940, 18.4670], color: "#a855f7" },
      { name: "Pandharpur Chandrabhaga Ghats", coords: [75.3278, 17.6778], color: "#f59e0b" },
      { name: "Pune Mula-Mutha Confluence (Bhide Bridge / Ekta Nagar)", coords: [73.8478, 18.5158], color: "#ec4899" }
    ];

    stations.forEach((st) => {
      const el = document.createElement("div");
      el.style.width = "14px";
      el.style.height = "14px";
      el.style.borderRadius = "50%";
      el.style.backgroundColor = st.color;
      el.style.border = "2px solid #ffffff";
      el.style.boxShadow = "0 0 6px rgba(0,0,0,0.8)";
      el.style.cursor = "pointer";

      const popup = new maplibregl.Popup({ offset: 12 }).setHTML(
        `<div class="text-xs font-bold">${st.name}</div>
         <div class="text-[11px] text-slate-400">Lat: ${st.coords[1]}, Lon: ${st.coords[0]}</div>`
      );

      new maplibregl.Marker({ element: el })
        .setLngLat(st.coords)
        .setPopup(popup)
        .addTo(this.map);
    });
  },

  updateCorridorLayer(geojson) {
    if (!this.map || !this.map.isStyleLoaded()) {
      window.pendingGeoJSON = geojson;
      return;
    }

    if (this.map.getSource("corridor-source")) {
      this.map.getSource("corridor-source").setData(geojson);
    } else {
      this.map.addSource("corridor-source", {
        type: "geojson",
        data: geojson
      });

      this.map.addLayer({
        id: "corridor-flood-fill",
        type: "fill",
        source: "corridor-source",
        filter: ["==", ["get", "feature_type"], "flood_corridor_polygon"],
        paint: {
          "fill-color": ["get", "fill_color"],
          "fill-opacity": 0.60
        }
      });

      this.map.addLayer({
        id: "corridor-flood-outline",
        type: "line",
        source: "corridor-source",
        filter: ["==", ["get", "feature_type"], "flood_corridor_polygon"],
        paint: {
          "line-color": ["get", "fill_color"],
          "line-width": 2.5
        }
      });

      this.map.addLayer({
        id: "river-thalweg-layer",
        type: "line",
        source: "corridor-source",
        filter: ["==", ["get", "feature_type"], "river_thalweg_line"],
        paint: {
          "line-color": "#e0f2fe",
          "line-width": 1.8,
          "line-dasharray": [2, 2]
        }
      });
    }

    this.markers.forEach((m) => m.remove());
    this.markers = [];

    const bridgeFeatures = geojson.features.filter(
      (f) => f.properties.feature_type === "bridge_crossing"
    );

    bridgeFeatures.forEach((bf) => {
      const props = bf.properties;
      const el = document.createElement("div");
      el.style.width = "13px";
      el.style.height = "13px";
      el.style.borderRadius = "3px";
      el.style.backgroundColor = props.marker_color;
      el.style.border = "2px solid #ffffff";
      el.style.boxShadow = "0 0 6px rgba(0,0,0,0.9)";
      el.style.cursor = "pointer";

      const popup = new maplibregl.Popup({ offset: 10 }).setHTML(
        `<div class="text-xs font-bold text-white">${props.name}</div>
         <div class="text-[11px] mt-1">Status: <strong style="color:${props.marker_color}">${props.status}</strong></div>
         <div class="text-[11px]">Deck Overtopping: <strong>${props.depth_over_deck_m} m</strong></div>
         <div class="text-[11px]">Wave ETA: <strong>+${props.wave_arrival_hours} hrs</strong></div>`
      );

      const marker = new maplibregl.Marker({ element: el })
        .setLngLat(bf.geometry.coordinates)
        .setPopup(popup)
        .addTo(this.map);

      this.markers.push(marker);
    });
  },

  flyToCorridor() {
    if (this.map) {
      this.map.flyTo({ center: [75.25, 17.84], zoom: 8.7, essential: true });
    }
  },

  flyToPuneUrban() {
    if (this.map) {
      this.map.flyTo({ center: [73.8567, 18.5204], zoom: 11.2, essential: true });
    }
  },

  showUserLocation(lat, lon, isInsideRisk) {
    if (!this.map) return;
    if (this.userMarker) this.userMarker.remove();

    const el = document.createElement("div");
    el.style.width = "16px";
    el.style.height = "16px";
    el.style.borderRadius = "50%";
    el.style.backgroundColor = isInsideRisk ? "#ef4444" : "#22c55e";
    el.style.border = "3px solid #ffffff";
    el.style.boxShadow = "0 0 12px rgba(255,255,255,0.9)";

    this.userMarker = new maplibregl.Marker({ element: el })
      .setLngLat([lon, lat])
      .setPopup(
        new maplibregl.Popup({ offset: 12 }).setHTML(
          `<div class="text-xs font-bold">${isInsideRisk ? "⚠️ INSIDE FLOOD CORRIDOR" : "✅ OUTSIDE ACTIVE FLOOD ZONE"}</div>
           <div class="text-[11px]">Lat: ${lat.toFixed(4)}, Lon: ${lon.toFixed(4)}</div>`
        )
      )
      .addTo(this.map);

    this.userMarker.togglePopup();
    this.map.flyTo({ center: [lon, lat], zoom: 11.5, essential: true });
  }
};
// END OF FILE