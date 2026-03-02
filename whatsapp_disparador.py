import re
import threading
import time
import urllib.parse
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from tkinter import END, BOTH, LEFT, RIGHT, X, Y, filedialog, messagebox, ttk
import tkinter as tk

import pandas as pd


EXPECTED_COLUMNS_HINT = ["nome", "telefone", "mensagem"]


@dataclass
class Contact:
    nome: str
    telefone: str
    mensagem: str


class WhatsAppDisparadorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Disparador WhatsApp - CSV/Excel")
        self.root.geometry("920x620")

        self.contacts: list[Contact] = []
        self.is_sending = False

        self.file_path_var = tk.StringVar()
        self.delay_var = tk.StringVar(value="12")

        self._build_ui()

    def _build_ui(self) -> None:
        top = ttk.Frame(self.root, padding=12)
        top.pack(fill=X)

        ttk.Label(top, text="Arquivo (CSV/XLSX):").pack(side=LEFT)
        ttk.Entry(top, textvariable=self.file_path_var, width=70).pack(side=LEFT, padx=8)
        ttk.Button(top, text="Selecionar", command=self.select_file).pack(side=LEFT)
        ttk.Button(top, text="Carregar", command=self.load_contacts).pack(side=LEFT, padx=8)

        template_frame = ttk.LabelFrame(self.root, text="Mensagem padrão", padding=10)
        template_frame.pack(fill=X, padx=12, pady=8)

        help_text = (
            "Use variáveis: {nome} e {telefone}. "
            "Se a coluna 'mensagem' existir e estiver preenchida, ela tem prioridade."
        )
        ttk.Label(template_frame, text=help_text).pack(anchor="w")

        self.template_text = tk.Text(template_frame, height=5)
        self.template_text.pack(fill=X, pady=8)
        self.template_text.insert(
            END,
            "Olá {nome}, tudo bem?\n"
            "Aqui é da Diten. Entramos em contato sobre seu cadastro/pagamento.\n"
            "Se preferir, responda por aqui."
        )

        options = ttk.Frame(self.root, padding=(12, 4))
        options.pack(fill=X)
        ttk.Label(options, text="Intervalo entre contatos (segundos):").pack(side=LEFT)
        ttk.Entry(options, textvariable=self.delay_var, width=8).pack(side=LEFT, padx=8)
        ttk.Button(options, text="Iniciar disparo assistido", command=self.start_sending).pack(side=LEFT)

        table_frame = ttk.Frame(self.root, padding=12)
        table_frame.pack(fill=BOTH, expand=True)

        columns = ("nome", "telefone", "mensagem")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=14)
        self.tree.heading("nome", text="Nome")
        self.tree.heading("telefone", text="Telefone")
        self.tree.heading("mensagem", text="Prévia da mensagem")
        self.tree.column("nome", width=180)
        self.tree.column("telefone", width=140)
        self.tree.column("mensagem", width=520)

        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side=LEFT, fill=BOTH, expand=True)
        scroll.pack(side=RIGHT, fill=Y)

        bottom = ttk.LabelFrame(self.root, text="Avisos importantes", padding=10)
        bottom.pack(fill=X, padx=12, pady=(0, 12))
        ttk.Label(
            bottom,
            text=(
                "• O programa abre o WhatsApp Web em cada contato para envio assistido.\n"
                "• Utilize apenas contatos com consentimento (LGPD) e respeite políticas do WhatsApp.\n"
                "• Recomendado: iniciar com listas pequenas para validação operacional."
            ),
            foreground="#8a5300",
        ).pack(anchor="w")

    def select_file(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Selecione sua planilha",
            filetypes=[
                ("Planilhas", "*.csv *.xlsx *.xls"),
                ("CSV", "*.csv"),
                ("Excel", "*.xlsx *.xls"),
                ("Todos os arquivos", "*.*"),
            ],
        )
        if file_path:
            self.file_path_var.set(file_path)

    def load_contacts(self) -> None:
        file_path = self.file_path_var.get().strip()
        if not file_path:
            messagebox.showwarning("Atenção", "Selecione um arquivo CSV ou Excel.")
            return

        try:
            df = self._read_dataframe(Path(file_path))
            contacts = self._parse_contacts(df)
        except Exception as exc:
            messagebox.showerror("Erro", f"Falha ao carregar contatos:\n{exc}")
            return

        self.contacts = contacts
        self._refresh_table()
        messagebox.showinfo("Sucesso", f"{len(self.contacts)} contatos carregados.")

    def _read_dataframe(self, path: Path) -> pd.DataFrame:
        suffix = path.suffix.lower()
        if suffix == ".csv":
            df = pd.read_csv(path)
        elif suffix in {".xlsx", ".xls"}:
            df = pd.read_excel(path)
        else:
            raise ValueError("Formato inválido. Use CSV, XLSX ou XLS.")

        df.columns = [str(col).strip().lower() for col in df.columns]
        return df

    def _parse_contacts(self, df: pd.DataFrame) -> list[Contact]:
        if "telefone" not in df.columns:
            raise ValueError(
                "A planilha precisa da coluna 'telefone'. "
                f"Colunas esperadas (sugestão): {', '.join(EXPECTED_COLUMNS_HINT)}"
            )

        if "nome" not in df.columns:
            df["nome"] = "Cliente"

        if "mensagem" not in df.columns:
            df["mensagem"] = ""

        contacts: list[Contact] = []
        for _, row in df.iterrows():
            phone = self._sanitize_phone(str(row.get("telefone", "")))
            if not phone:
                continue

            nome = str(row.get("nome", "Cliente")).strip() or "Cliente"
            mensagem = str(row.get("mensagem", "")).strip()
            contacts.append(Contact(nome=nome, telefone=phone, mensagem=mensagem))

        if not contacts:
            raise ValueError("Nenhum contato válido encontrado na planilha.")

        return contacts

    @staticmethod
    def _sanitize_phone(raw: str) -> str:
        digits = re.sub(r"\D", "", raw)
        if len(digits) < 10:
            return ""

        if len(digits) in {10, 11}:
            digits = f"55{digits}"

        return digits

    def _refresh_table(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        template = self.template_text.get("1.0", END).strip()
        for c in self.contacts:
            msg = c.mensagem or self._render_template(template, c)
            self.tree.insert("", END, values=(c.nome, c.telefone, msg[:120]))

    @staticmethod
    def _render_template(template: str, contact: Contact) -> str:
        return (
            template.replace("{nome}", contact.nome)
            .replace("{telefone}", contact.telefone)
            .strip()
        )

    def start_sending(self) -> None:
        if self.is_sending:
            messagebox.showwarning("Atenção", "O disparo já está em andamento.")
            return

        if not self.contacts:
            messagebox.showwarning("Atenção", "Carregue contatos antes de iniciar.")
            return

        try:
            delay = int(self.delay_var.get().strip())
            if delay < 5:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Atenção", "Informe um intervalo válido (mínimo 5 segundos).")
            return

        template = self.template_text.get("1.0", END).strip()
        if not template:
            messagebox.showwarning("Atenção", "Digite uma mensagem padrão.")
            return

        proceed = messagebox.askyesno(
            "Confirmação",
            "O WhatsApp Web será aberto contato a contato. Deseja continuar?",
        )
        if not proceed:
            return

        self.is_sending = True
        thread = threading.Thread(target=self._send_worker, args=(template, delay), daemon=True)
        thread.start()

    def _send_worker(self, template: str, delay: int) -> None:
        failures = 0
        for index, contact in enumerate(self.contacts, start=1):
            message = contact.mensagem or self._render_template(template, contact)
            url = self._build_whatsapp_url(contact.telefone, message)
            ok = webbrowser.open(url)
            if not ok:
                failures += 1

            self.root.after(
                0,
                lambda i=index, total=len(self.contacts): self.root.title(
                    f"Disparador WhatsApp - enviando {i}/{total}"
                ),
            )
            time.sleep(delay)

        self.is_sending = False
        self.root.after(0, lambda: self._finish_message(failures))

    @staticmethod
    def _build_whatsapp_url(phone: str, message: str) -> str:
        encoded = urllib.parse.quote(message)
        return f"https://web.whatsapp.com/send?phone={phone}&text={encoded}"

    def _finish_message(self, failures: int) -> None:
        self.root.title("Disparador WhatsApp - CSV/Excel")
        if failures:
            messagebox.showwarning(
                "Concluído com alertas",
                f"Disparo concluído, porém {failures} links não puderam ser abertos.",
            )
        else:
            messagebox.showinfo("Concluído", "Disparo assistido finalizado.")


def main() -> None:
    root = tk.Tk()
    app = WhatsAppDisparadorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
