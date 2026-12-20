const form = document.querySelector("form");
const input = document.querySelector("#url");
const button = form.querySelector("button[type=submit]");
const statusBox = document.querySelector("#status");
const link = document.querySelector("#file");
const example = document.querySelector("#example");
let worker, timer;

function setBusy(busy) {
  form.setAttribute("aria-busy", String(busy));
  input.readOnly = button.disabled = example.disabled = busy;
  if (!busy) clearTimeout(timer);
}

function show(text, error = false) {
  statusBox.textContent = text;
  statusBox.classList.toggle("error", error);
}

function reset() {
  show("");
  if (link.href) URL.revokeObjectURL(link.href);
  link.removeAttribute("href");
  link.hidden = true;
}

function fail() {
  worker?.terminate();
  worker = null;
  setBusy(false);
  show("変換処理を完了できませんでした。通信環境を確認して再試行してください。", true);
}

example.onclick = () => {
  reset();
  input.value = input.placeholder;
  input.focus();
};
input.oninput = reset;
form.onsubmit = event => {
  event.preventDefault();
  if (button.disabled) return;
  reset();
  const url = input.value.trim();
  if (!/^https:\/\/laws\.e-gov\.go\.jp\/(law|api\/1\/lawdata)\/[a-z0-9]+\/?(#.*)?$/i.test(url)) {
    show("https://laws.e-gov.go.jp/law/法令ID の形式で入力してください。時点指定には対応していません。", true);
    input.focus();
    return;
  }
  setBusy(true);
  show("変換を準備しています…");
  timer = setTimeout(fail, 180000);
  try {
    worker ??= new Worker("./worker.js");
    worker.onerror = fail;
    worker.onmessage = ({data}) => {
      if (data.status) return show(data.status);
      setBusy(false);
      if (data.error) return show(data.error, true);
      link.href = URL.createObjectURL(new Blob([data.markdown], {type: "text/markdown;charset=utf-8"}));
      link.download = data.filename;
      link.textContent = data.filename + " を再ダウンロード";
      link.hidden = false;
      show("変換が完了しました。");
      link.click();
    };
    worker.postMessage(url);
  } catch {
    fail();
  }
};
