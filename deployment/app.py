import json

import gradio as gr
import ollama

MODEL_BEFORE = "jadwal-base"   # dibuat dari Modelfile.base
MODEL_AFTER = "jadwal-ft"      # dibuat dari Modelfile

CONTOH = [
    "guys rapat divisi tgl 4 Januari 2027 jam 19.00 di Zoom ya",
    "seminar AI tgl 15 Januari 2027 jam 9 pagi di Aula, CP Kak Dina",
    "futsal angkatan 8 Januari 2027 jam 16.00-18.00 di GOR",
    "wkwk tugasnya susah bgt",
]


def tanya(model, pesan):
    """Kirim satu pesan ke model Ollama, kembalikan JSON yang dirapikan."""
    try:
        hasil = ollama.chat(model=model, messages=[{"role": "user", "content": pesan}])
    except Exception as e:
        return f"Gagal memanggil model '{model}': {e}"
    teks = hasil["message"]["content"].strip()
    try:
        return json.dumps(json.loads(teks), indent=2, ensure_ascii=False)
    except json.JSONDecodeError:
        return teks  # bukan JSON valid, tampilkan apa adanya


def bandingkan(pesan):
    if not pesan.strip():
        return "", ""
    return tanya(MODEL_BEFORE, pesan), tanya(MODEL_AFTER, pesan)


with gr.Blocks(title="Chat to Calendar") as demo:
    gr.Markdown("# Chat to Calendar\nPerbandingan Qwen 2.5 1.5B sebelum dan sesudah fine-tuning")
    pesan = gr.Textbox(label="Pesan chat grup", lines=3, placeholder="Tempel pesan di sini...")
    tombol = gr.Button("Ekstrak jadwal", variant="primary")
    with gr.Row():
        sebelum = gr.Code(label="Sebelum fine-tuning")
        sesudah = gr.Code(label="Sesudah fine-tuning")
    gr.Examples(CONTOH, inputs=pesan)
    tombol.click(bandingkan, inputs=pesan, outputs=[sebelum, sesudah])

if __name__ == "__main__":
    demo.launch()
