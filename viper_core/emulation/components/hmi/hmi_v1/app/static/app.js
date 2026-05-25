async function refreshTanks() {
  try {
    const response = await fetch("/api/tanks", {
      method: "GET",
      credentials: "same-origin",
      cache: "no-store",
    });

    if (!response.ok) {
      console.warn("Tank refresh failed:", response.status);
      return;
    }

    const tanks = await response.json();

    for (const tank of tanks) {
      const row = document.querySelector(`[data-tank-id="${tank.id}"]`);

      if (!row) {
        continue;
      }

      const status = row.querySelector(".status");
      const waterFill = row.querySelector(".water-fill");
      const pump = row.querySelector(".pump");
  const valve = row.querySelector(".valve");

      status.textContent = tank.online ? "● Online" : "● Offline";
      status.className = tank.online ? "status online" : "status offline";

      row.querySelector(".level").textContent = tank.online ? tank.level : "-";
      row.querySelector(".level-pct").textContent = tank.online ? `${tank.level_pct}%` : "-";
      row.querySelector(".min-level").textContent = tank.online ? tank.min_level : "-";
      row.querySelector(".max-level").textContent = tank.online ? tank.max_level : "-";

      waterFill.style.height = tank.online ? `${tank.level_pct}%` : "0%";

      pump.className = tank.pump ? "device pump active" : "device pump";
      valve.className = tank.valve ? "device valve active" : "device valve";

      row.querySelector(".pump-state").textContent = tank.pump ? "ON" : "OFF";
      row.querySelector(".valve-state").textContent = tank.valve ? "OPEN" : "CLOSED";
    }
  } catch (error) {
    console.warn("Tank refresh error:", error);
  }
}

setInterval(refreshTanks, 2000);

function validateLimits(form) {
  const minLevel = Number(form.min_level.value);
  const maxLevel = Number(form.max_level.value);

  if (minLevel < 0 || minLevel > 100) {
    alert("Min level must be between 0 and 100.");
    return false;
  }

  if (maxLevel < 0 || maxLevel > 100) {
    alert("Max level must be between 0 and 100.");
    return false;
  }

  if (minLevel >= maxLevel) {
    alert("Min level must be less than max level.");
    return false;
  }

  return true;
}