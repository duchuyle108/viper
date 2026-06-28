window.viperProcessUpdaters = window.viperProcessUpdaters || {};
window.viperProcessFormValidators = window.viperProcessFormValidators || {};

window.viperProcessUpdaters.basic_water_tank = function updateBasicWaterTank(row, process) {
  const status = row.querySelector(".status");
  const waterFill = row.querySelector(".water-fill");
  const pump = row.querySelector(".pump");
  const valve = row.querySelector(".valve");

  status.textContent = process.online ? "● Online" : "● Offline";
  status.className = process.online ? "status online" : "status offline";

  row.querySelector(".level").textContent = process.online ? process.level : "-";
  row.querySelector(".level-pct").textContent = process.online ? `${process.level_pct}%` : "-";
  row.querySelector(".min-level").textContent = process.online ? process.min_level : "-";
  row.querySelector(".max-level").textContent = process.online ? process.max_level : "-";
  row.querySelector(".plc-endpoint").textContent = `${process.plc_ip}:${process.plc_modbus_port}`;

  waterFill.style.height = process.online ? `${process.level_pct}%` : "0%";

  pump.className = process.pump ? "device pump active" : "device pump";
  valve.className = process.valve ? "device valve active" : "device valve";

  row.querySelector(".pump-state").textContent = process.pump ? "ON" : "OFF";
  row.querySelector(".valve-state").textContent = process.valve ? "OPEN" : "CLOSED";
};

window.viperProcessFormValidators.basic_water_tank = function validateBasicWaterTank(form) {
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
};
