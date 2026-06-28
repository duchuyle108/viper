window.viperProcessUpdaters = window.viperProcessUpdaters || {};
window.viperProcessFormValidators = window.viperProcessFormValidators || {};

async function refreshProcesses() {
  try {
    const response = await fetch("/api/processes", {
      method: "GET",
      credentials: "same-origin",
      cache: "no-store",
    });

    if (!response.ok) {
      console.warn("Process refresh failed:", response.status);
      return;
    }

    const processes = await response.json();

    for (const process of processes) {
      const row = document.querySelector(`[data-process-name="${process.name}"]`);
      const updater = window.viperProcessUpdaters[process.type];

      if (!row || !updater) {
        continue;
      }
      updater(row, process);
    }
  } catch (error) {
    console.warn("Process refresh error:", error);
  }
}

setInterval(refreshProcesses, window.viperPollIntervalMs || 2000);

function validateProcessForm(form) {
  const processType = form.dataset.processType;
  const validator = window.viperProcessFormValidators[processType];
  return validator ? validator(form) : true;
}
