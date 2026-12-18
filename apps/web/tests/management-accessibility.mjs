// TA-20. Check static affordances only. Never serialize the page, field
// values, registry rows or the snapshot into a failure or evidence file.
function readableText(control) {
  // These controls use opaque text over flat colors. Reject unsupported
  // paint instead of assuming a convenient backdrop.
  const rgb = (value) => {
    const match = /^rgb\((\d+), (\d+), (\d+)\)$/.exec(value);
    return match?.slice(1).map(Number);
  };
  const luminance = (color) => {
    const [r, g, b] = color.map((n) => {
      const channel = n / 255;
      return channel <= 0.04045
        ? channel / 12.92
        : ((channel + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const foreground = rgb(getComputedStyle(control).color);
  if (!foreground) return false;
  let background;
  for (let node = control; node; node = node.parentElement) {
    const style = getComputedStyle(node);
    if (
      style.opacity !== "1" ||
      style.filter !== "none" ||
      style.mixBlendMode !== "normal"
    )
      return false;
    if (background) continue;
    if (style.backgroundImage !== "none") return false;
    if (style.backgroundColor === "rgba(0, 0, 0, 0)") continue;
    background = rgb(style.backgroundColor);
    if (!background) return false;
  }
  if (!background) return false;
  const a = luminance(foreground);
  const b = luminance(background);
  return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05) >= 4.5;
}

export async function verifyManagementAccessibility(
  page,
  surface,
  require,
  stage,
) {
  require(surface === "registry" || surface === "organization");
  const controls =
    surface === "registry"
      ? [
          ["button", "Apply filters"],
          ["button", "Create draft"],
        ]
      : [
          ["link", "Manage participants"],
          ["link", "Edit settings and view history"],
        ];
  for (const [role, name] of controls) {
    stage(surface + "-accessibility");
    const control = page.getByRole(role, { name, exact: true });
    await control.waitFor({ state: "visible" });
    require(await control.isEnabled());
    // Inspect the computed accessible role and name, not just DOM text.
    const tree = await control.ariaSnapshot();
    require(tree.startsWith("- " + role + ' "' + name + '"'));
    stage(surface + "-contrast");
    require(await control.evaluate(readableText));
  }
}
