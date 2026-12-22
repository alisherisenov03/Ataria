// 3D blocks of the guide: ".lab" (attachments and speeds) and ".tour" (first start, parts of the machine).
// The heavy viewer (/3d/viewer.js) and the model are fetched only when a block comes close to the screen.
export async function open3d(box) {
  box.classList.add("loading");
  try {
    const { mount } = await import("/3d/viewer.js");
    const v = await mount(box);
    box.classList.add("ready");
    return v;
  } finally { box.classList.remove("loading"); }
}

const fail = () => document.documentElement.classList.remove("gl"); // CSS then shows the plain lists and photos
function near(el, start) {
  const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { io.disconnect(); start(); } }, { rootMargin: "350px 0px" });
  io.observe(el);
}
const press = (list, on) => list.forEach((b) => b.setAttribute("aria-pressed", String(b === on)));

function lab(el) {
  const d = JSON.parse(el.dataset.lab), t = d.t, note = el.querySelector(".lab-note"), bowl = el.querySelector(".lab-bowl");
  const tools = [...el.querySelectorAll("[data-tool]")], speeds = [...el.querySelectorAll("[data-speed]")];
  let tool = d.tool, speed = 0, open = 1, v = null;
  const draw = () => {
    const x = d.tools[tool];
    press(tools, tools.find((b) => b.dataset.tool === tool)); press(speeds, speeds[speed]);
    speeds.forEach((b, i) => (b.disabled = i > x.max));
    note.textContent = speed ? `${x.name}, ${t.speed} ${speed}. ${x.for}. ${speed === 1 ? t.first : ""}` : `${t.idle}${x.max < 6 ? " " + t.limit : ""}`;
    bowl.textContent = open ? t.clear : t.steel; bowl.hidden = !x.bowl;
    v?.set({ tool, speed, open });
  };
  tools.forEach((b) => b.addEventListener("click", () => { tool = b.dataset.tool; speed = Math.min(speed, d.tools[tool].max); draw(); }));
  speeds.forEach((b) => b.addEventListener("click", () => { speed = +b.dataset.speed; draw(); }));
  bowl.addEventListener("click", () => { open = open ? 0 : 1; draw(); });
  draw();
  near(el, () => open3d(el.querySelector(".stage3d")).then((x) => { v = x; v.onTime(() => { speed = 0; draw(); }); draw(); }).catch(fail));
}

function tour(el) {
  const sets = JSON.parse(el.dataset.tour), tabs = [...el.querySelectorAll(".tour-tabs button")], txt = [...el.querySelectorAll(".tour-txt > div")], [back, next] = el.querySelectorAll("[data-go]");
  let i = 0, v = null;
  const go = (k) => {
    i = Math.max(0, Math.min(sets.length - 1, k));
    press(tabs, tabs[i]); txt.forEach((x, n) => (x.hidden = n !== i));
    back.disabled = i === 0; next.disabled = i === sets.length - 1;
    const row = tabs[0].parentElement; row.scrollTo({ left: tabs[i].offsetLeft - row.offsetLeft - 24, behavior: "smooth" });
    v?.set(sets[i]);
  };
  tabs.forEach((b, k) => b.addEventListener("click", () => go(k)));
  back.addEventListener("click", () => go(i - 1)); next.addEventListener("click", () => go(i + 1));
  near(el, () => open3d(el.querySelector(".stage3d")).then((x) => { v = x; v.set(sets[i]); }).catch(fail));
}

export function init() {
  if (!document.documentElement.classList.contains("gl")) return;
  document.querySelectorAll(".lab").forEach(lab);
  document.querySelectorAll(".tour").forEach(tour);
}
