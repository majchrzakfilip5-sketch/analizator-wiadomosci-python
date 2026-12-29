// Cała logika i HTML powstają w Pythonie. Ten plik tylko wysyła formularz w tle
// i podmienia fragmenty strony oznaczone data-region, żeby strona się nie przeładowywała.
// Bez JavaScriptu formularz działa jako zwykły POST.

const form = document.getElementById("form");
const textarea = form.elements.tekst;
const select = form.elements.produkt;
const submit = form.querySelector(".submit");
const exampleButton = document.getElementById("example");
const submitText = submit.querySelector("span");
const submitLabel = submitText.textContent;
const region = (name) => document.querySelector(`[data-region="${name}"]`);
let exampleIndex = 0;

function swapRegions(html) {
  const next = new DOMParser().parseFromString(html, "text/html");
  const open = [...document.querySelectorAll("details[open]")].map((item) => item.id);
  for (const fresh of next.querySelectorAll("[data-region]")) {
    region(fresh.dataset.region).replaceWith(fresh);
  }
  for (const id of open) document.getElementById(id)?.setAttribute("open", "");
}

function setBusy(busy) {
  submit.disabled = busy;
  submitText.textContent = busy ? "AI czyta wiadomość..." : submitLabel;
  select.disabled = busy;
  region("wynik").inert = busy;
  region("wynik").classList.toggle("is-busy", busy);
}

// Po analizie pokaż odpowiedź AI. Na szerokim ekranie także produkt, który się zmienił.
function showAnswer() {
  const answer = document.querySelector(".answer");
  if (!answer) return;
  if (window.matchMedia("(min-width: 1081px)").matches) {
    const panel = document.querySelector(".panel");
    document.querySelector(".product--updated").scrollIntoView();
    panel.scrollTop += answer.getBoundingClientRect().top - panel.getBoundingClientRect().top;
  } else {
    answer.scrollIntoView();
  }
}

async function send(action) {
  const data = new FormData(form);
  data.set("akcja", action);
  setBusy(true);
  try {
    const response = await fetch("/", { method: "POST", body: data });
    const html = await response.text();
    if (!html.includes("data-region")) throw new Error(`HTTP ${response.status}`);
    swapRegions(html);
    showAnswer();
  } catch {
    const message = document.createElement("p");
    message.className = "error";
    message.textContent = "Nie udało się połączyć z serwerem. Spróbuj ponownie.";
    region("blad").replaceChildren(message);
  } finally {
    setBusy(false);
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  if (submit.disabled) return;
  const action = event.submitter?.value || "analizuj";
  if (action === "reset") textarea.value = "";
  send(action);
});

select.addEventListener("change", () => {
  exampleIndex = 0;
  textarea.value = "";
});

exampleButton.hidden = false;
exampleButton.addEventListener("click", () => {
  const examples = JSON.parse(select.selectedOptions[0].dataset.examples);
  textarea.value = examples[exampleIndex % examples.length];
  exampleIndex += 1;
});

textarea.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    form.requestSubmit(submit);
  }
});
