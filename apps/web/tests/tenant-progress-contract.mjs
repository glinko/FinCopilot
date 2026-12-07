// Expected hosted snapshot presentation, including an unapproved denominator.
export function progressPresentation(phase) {
  if (!phase || !Array.isArray(phase.tasks) || !Number.isInteger(phase.accepted) || phase.accepted < 0) {
    throw new Error("Invalid phase acceptance");
  }
  const completed = phase.tasks.filter((task) => task.status === "completed" && task.acceptance?.accepted === true).length;
  if (completed !== phase.accepted) throw new Error("Incorrect accepted count");
  if (phase.mandatory === null) {
    if (phase.progress !== null) throw new Error("Unapproved percentage");
    return {
      value: "—",
      suffix: "",
      label: phase.tasks.length ? `${phase.accepted} steps completed · phase total awaits approval` : "Phase total awaits approval",
    };
  }
  if (!Number.isInteger(phase.mandatory) || phase.mandatory < 1 || phase.mandatory !== phase.tasks.length || phase.accepted > phase.mandatory || !Number.isFinite(phase.progress) || phase.progress < 0 || phase.progress > 100) {
    throw new Error("Invalid approved percentage");
  }
  return {
    value: String(phase.progress),
    suffix: "%",
    label: `${phase.accepted} of ${phase.mandatory} mandatory tasks accepted`,
  };
}

export function phaseForTask(snapshot, taskId) {
  const phases = snapshot.phases.filter((phase) => phase.tasks.some((task) => task.id === taskId));
  if (phases.length !== 1 || !Number.isInteger(phases[0].id) || phases[0].id < 0 || phases[0].id > 99) {
    throw new Error("Task phase is missing or ambiguous");
  }
  return phases[0];
}
