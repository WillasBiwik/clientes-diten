# Disparador WhatsApp para Windows (CSV/Excel)

Aplicativo desktop (Python/Tkinter) para importar contatos de planilhas e abrir o WhatsApp Web em sequência com mensagens personalizadas.

## Recursos
- Importa contatos de **CSV, XLSX e XLS**.
- Aceita colunas: `telefone` (obrigatória), `nome` (opcional), `mensagem` (opcional).
- Mensagem padrão com variáveis `{nome}` e `{telefone}`.
- Disparo assistido com intervalo configurável entre contatos.

> Observação: este app abre links do WhatsApp Web contato a contato. O envio final ocorre no WhatsApp Web e deve respeitar políticas da plataforma e LGPD.

## Estrutura de planilha (exemplo)
| nome | telefone | mensagem |
|------|----------|----------|
| Maria | 75999998888 | Olá Maria, temos uma condição especial hoje. |
| João | (75) 98888-7777 | |

Se `mensagem` estiver vazia, o sistema usa a mensagem padrão da interface.

## Como rodar em desenvolvimento
1. Instale Python 3.11+ no Windows.
2. No terminal:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python whatsapp_disparador.py
```

## Como gerar instalador/executável para Windows
No prompt de comando (Windows), dentro da pasta do projeto:

```bat
build_windows.bat
```

Ao final, o executável estará em:

- `dist\DisparadorWhatsApp.exe`

## Recomendações de uso
- Trabalhe apenas com contatos com consentimento.
- Faça lotes pequenos de teste antes de campanhas maiores.
- Mantenha mensagens claras, com opção de não receber mais mensagens.
