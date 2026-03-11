/**
 * Dashboard logic: stats, map (Leaflet), alert feed, live polling, dark mode.
 * Polls /api/alerts and /api/stats every 5 seconds.
 */

(function () {
    "use strict";

    // Philippines center (for Leaflet)
    const PH_CENTER = [12.8797, 121.774];
    const PH_ZOOM = 6;

    // Color mapping for emergency types (green=landslide, yellow=medical, red=fire, blue=flood, white=assistance)
    const COLOR_MAP = {
        green: "#22c55e",
        yellow: "#eab308",
        red: "#ef4444",
        blue: "#3b82f6",
        white: "#f1f5f9",
    };

    let map = null;
    let markersLayer = null;
    const POLL_INTERVAL_MS = 5000;

    // ----- Dark mode -----
    function initDarkMode() {
        const toggle = document.getElementById("dark-mode-toggle");
        const html = document.documentElement;
        const iconSun = document.getElementById("icon-sun");
        const iconMoon = document.getElementById("icon-moon");

        if (localStorage.getItem("dark") === "true") {
            html.classList.add("dark");
            if (iconSun) iconSun.classList.remove("hidden");
            if (iconMoon) iconMoon.classList.add("hidden");
        } else {
            html.classList.remove("dark");
            if (iconSun) iconSun.classList.add("hidden");
            if (iconMoon) iconMoon.classList.remove("hidden");
        }

        if (toggle) {
            toggle.addEventListener("click", function () {
                html.classList.toggle("dark");
                const isDark = html.classList.contains("dark");
                localStorage.setItem("dark", isDark);
                if (iconSun) iconSun.classList.toggle("hidden", !isDark);
                if (iconMoon) iconMoon.classList.toggle("hidden", isDark);
            });
        }
    }

    // ----- Map -----
    function getMarkerColor(colorKey) {
        const key = (colorKey || "white").toLowerCase();
        return COLOR_MAP[key] || COLOR_MAP.white;
    }

    function initMap() {
        const container = document.getElementById("map");
        const skeleton = document.getElementById("map-skeleton");
        if (!container || !skeleton) return;

        // Show map container first so Leaflet gets correct dimensions (avoids wrong center/tiles)
        container.style.display = "block";
        skeleton.style.display = "none";

        // Defer map init so layout has run and container has size
        setTimeout(function () {
            map = L.map("map", { center: PH_CENTER, zoom: PH_ZOOM }).setView(PH_CENTER, PH_ZOOM);
            L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
                attribution: "© OpenStreetMap contributors",
            }).addTo(map);

            markersLayer = L.layerGroup().addTo(map);

            // Force correct view and tile refresh (Philippines)
            map.setView(PH_CENTER, PH_ZOOM);
            map.invalidateSize();
        }, 50);
    }

    function updateMapMarkers(alerts) {
        if (!markersLayer) return;
        markersLayer.clearLayers();

        (alerts || []).forEach(function (alert) {
            const color = getMarkerColor(alert.color);
            const marker = L.circleMarker([alert.latitude, alert.longitude], {
                radius: 10,
                fillColor: color,
                color: "#1e293b",
                weight: 1.5,
                opacity: 1,
                fillOpacity: 0.9,
            });
            const timeStr = alert.created_at ? new Date(alert.created_at).toLocaleString() : "—";
            marker.bindPopup(
                "<strong>" + escapeHtml(alert.emergency_type) + "</strong><br>" +
                "Device: " + escapeHtml(alert.device_id) + "<br>" +
                "Time: " + escapeHtml(timeStr)
            );
            markersLayer.addLayer(marker);
        });
    }

    function escapeHtml(text) {
        if (!text) return "";
        const div = document.createElement("div");
        div.textContent = text;
        return div.innerHTML;
    }

    // ----- Stats -----
    function updateStats(stats) {
        const totalEl = document.getElementById("stat-total");
        const activeEl = document.getElementById("stat-active");
        const devicesEl = document.getElementById("stat-devices");
        if (totalEl) totalEl.textContent = stats.total_alerts ?? "—";
        if (activeEl) activeEl.textContent = stats.active_emergencies ?? "—";
        if (devicesEl) devicesEl.textContent = stats.devices_reporting ?? "—";
    }

    // ----- Alert feed -----
    function getBadgeClass(color) {
        const key = (color || "white").toLowerCase();
        return "badge-" + key;
    }

    function formatTime(iso) {
        if (!iso) return "—";
        const d = new Date(iso);
        const now = new Date();
        const diffMs = now - d;
        if (diffMs < 60000) return "Just now";
        if (diffMs < 3600000) return Math.floor(diffMs / 60000) + "m ago";
        if (diffMs < 86400000) return Math.floor(diffMs / 3600000) + "h ago";
        return d.toLocaleDateString() + " " + d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    }

    function renderAlertFeed(alerts) {
        const skeleton = document.getElementById("feed-skeleton");
        const list = document.getElementById("feed-list");
        const empty = document.getElementById("feed-empty");

        if (!list) return;

        if (skeleton) skeleton.classList.add("hidden");
        list.classList.remove("hidden");

        if (!alerts || alerts.length === 0) {
            if (empty) {
                empty.classList.remove("hidden");
                list.innerHTML = "";
            }
            return;
        }

        if (empty) empty.classList.add("hidden");
        list.innerHTML = alerts.slice(0, 30).map(function (alert) {
            const badgeClass = getBadgeClass(alert.color);
            const timeStr = formatTime(alert.created_at);
            return (
                '<div class="alert-item p-3 rounded-lg bg-slate-50 dark:bg-slate-700/50 border border-slate-200 dark:border-slate-600">' +
                '<div class="flex items-center justify-between gap-2 flex-wrap">' +
                '<span class="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ' + badgeClass + '">' + escapeHtml(alert.emergency_type) + "</span>" +
                '<span class="text-xs text-slate-500 dark:text-slate-400">' + escapeHtml(timeStr) + "</span>" +
                "</div>" +
                '<p class="text-sm font-medium text-slate-700 dark:text-slate-300 mt-1">' + escapeHtml(alert.device_id) + "</p>" +
                "</div>"
            );
        }).join("");
    }

    // ----- Fetch & poll -----
    function fetchStats() {
        fetch("/api/stats")
            .then(function (r) { return r.ok ? r.json() : Promise.reject(r); })
            .then(updateStats)
            .catch(function () {
                document.getElementById("live-dot").classList.remove("bg-emerald-500");
                document.getElementById("live-dot").classList.add("bg-amber-500");
            });
    }

    function fetchAlerts() {
        fetch("/api/alerts")
            .then(function (r) { return r.ok ? r.json() : Promise.reject(r); })
            .then(function (data) {
                document.getElementById("live-dot").classList.add("bg-emerald-500");
                document.getElementById("live-dot").classList.remove("bg-amber-500");
                updateMapMarkers(data.alerts);
                renderAlertFeed(data.alerts);
            })
            .catch(function () {
                document.getElementById("live-dot").classList.remove("bg-emerald-500");
                document.getElementById("live-dot").classList.add("bg-amber-500");
            });
    }

    function poll() {
        fetchStats();
        fetchAlerts();
    }

    // ----- Init -----
    function init() {
        initDarkMode();
        initMap();
        poll();
        setInterval(poll, POLL_INTERVAL_MS);
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
