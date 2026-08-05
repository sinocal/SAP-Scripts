import os
import queue
import subprocess
import sys
import threading
import tkinter.messagebox as messagebox

import customtkinter as ctk

ctk.set_appearance_mode("system")
ctk.set_default_color_theme("blue")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class SapHub(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("SAP Master Hub")
        self.geometry("400x400")
        self.minsize(400, 400)

        self.log_queue = queue.Queue()
        self.job_running = False

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self.grid_columnconfigure(0, weight=1)

        self._build_liberar_section()
        self._build_liberar_msg_section()
        self._build_precios_section()
        self._build_log_section()

        self.after(150, self._poll_queue)

    # ------------------------------------------------------------------ UI

    def _build_liberar_section(self):
        frame = ctk.CTkFrame(self)
        frame.grid(row=0, column=0, padx=12, pady=(8, 3), sticky="ew")
        frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(frame, text="N° documento (opcional):").grid(
            row=0, column=0, padx=(8, 6), pady=(8, 3), sticky="w"
        )
        self.entry_doc_liberar = ctk.CTkEntry(
            frame, placeholder_text="ej. 4209722320 (vacío = todos)"
        )
        self.entry_doc_liberar.grid(row=0, column=1, padx=(0, 8), pady=(8, 3), sticky="ew")

        self.btn_liberar = ctk.CTkButton(
            frame,
            text="Liberar pedidos (ME28)",
            command=self.on_liberar,
            height=32,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.btn_liberar.grid(row=1, column=0, columnspan=2, padx=8, pady=6, sticky="ew")

    def _build_liberar_msg_section(self):
        frame = ctk.CTkFrame(self)
        frame.grid(row=1, column=0, padx=12, pady=3, sticky="ew")
        frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(frame, text="N° documento (requerido):").grid(
            row=0, column=0, padx=(8, 6), pady=(8, 3), sticky="w"
        )
        self.entry_doc_msg = ctk.CTkEntry(frame, placeholder_text="ej. 4209777610")
        self.entry_doc_msg.grid(row=0, column=1, padx=(0, 8), pady=(8, 3), sticky="ew")

        self.btn_liberar_msg = ctk.CTkButton(
            frame,
            text="Liberar pedido por mensaje (ME29N)",
            command=self.on_liberar_mensaje,
            height=32,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.btn_liberar_msg.grid(row=1, column=0, columnspan=2, padx=8, pady=6, sticky="ew")

    def _build_precios_section(self):
        frame = ctk.CTkFrame(self)
        frame.grid(row=2, column=0, padx=12, pady=3, sticky="ew")
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkButton(
            frame,
            text="Actualizar precios (Próximamente)",
            state="disabled",
            height=32,
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, padx=8, pady=6, sticky="ew")

    def _build_log_section(self):
        self.grid_rowconfigure(3, weight=1)

        frame = ctk.CTkFrame(self)
        frame.grid(row=3, column=0, padx=12, pady=(3, 8), sticky="nsew")
        frame.grid_rowconfigure(1, weight=1)
        frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            frame, text="Registro de ejecución", font=ctk.CTkFont(size=12, weight="bold")
        ).grid(row=0, column=0, padx=8, pady=(6, 3), sticky="w")

        self.log_box = ctk.CTkTextbox(frame, state="disabled", wrap="word")
        self.log_box.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="nsew")

    # ------------------------------------------------------------- helpers

    def log(self, msg: str):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _clear_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

    def _set_buttons_enabled(self, enabled: bool):
        state = "normal" if enabled else "disabled"
        self.btn_liberar.configure(state=state)
        self.btn_liberar_msg.configure(state=state)

    def _start_job(self, status_text: str):
        self._clear_log()
        self.job_running = True
        self._set_buttons_enabled(False)
        self.log(status_text)

    def _finish_job(self):
        self.job_running = False
        self._set_buttons_enabled(True)

    def _poll_queue(self):
        try:
            while True:
                kind, payload = self.log_queue.get_nowait()
                if kind == "log":
                    self.log(payload)
                elif kind == "done":
                    self._finish_job()
        except queue.Empty:
            pass
        self.after(150, self._poll_queue)

    def _on_close(self):
        if self.job_running:
            if not messagebox.askyesno(
                "Proceso en curso",
                "Hay una automatización de SAP en curso. ¿Cerrar de todas formas?",
            ):
                return
        self.destroy()

    # -------------------------------------------------------------- ME28

    def on_liberar(self):
        if self.job_running:
            return

        n_documento = self.entry_doc_liberar.get().strip() or None
        maximize = False

        self._start_job("Liberando pedidos (ME28)...")
        threading.Thread(target=self._run_script, args=("liberar.py", n_documento, maximize), daemon=True).start()

    # ------------------------------------------------------------- ME29N

    def on_liberar_mensaje(self):
        if self.job_running:
            return

        n_documento = self.entry_doc_msg.get().strip()
        if not n_documento:
            self.log("Debe ingresar un N° de documento para liberar por mensaje.")
            return

        maximize = False

        self._start_job("Liberando pedido por mensaje (ME29N)...")
        threading.Thread(target=self._run_script, args=("liberar_msg.py", n_documento, maximize), daemon=True).start()

    # ------------------------------------------------------------ scripts

    def _run_script(self, script_name, n_documento, maximize=False):
        cmd = [sys.executable, "-u", os.path.join(BASE_DIR, script_name)]
        if n_documento:
            cmd += ["-d", n_documento]
        cmd += ["-m", "true" if maximize else "false"]

        try:
            proc = subprocess.Popen(
                cmd,
                cwd=BASE_DIR,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            for line in proc.stdout:
                self.log_queue.put(("log", line.rstrip()))
            proc.wait()

            if proc.returncode != 0:
                self.log_queue.put(
                    ("log", f"{script_name} terminó con código de error {proc.returncode}.")
                )
            else:
                self.log_queue.put(("log", "Listo."))
        except Exception as e:
            self.log_queue.put(("log", f"Error al ejecutar {script_name}: {e}"))
        finally:
            self.log_queue.put(("done", None))


if __name__ == "__main__":
    app = SapHub()
    app.mainloop()
