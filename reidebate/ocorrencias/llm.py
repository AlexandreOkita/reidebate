"""Chamada ao Claude com saída estruturada. Dois backends: assinatura (`claude -p`) ou API."""
from __future__ import annotations

import json
import subprocess
import tempfile

from pydantic import BaseModel, ValidationError

SISTEMA = """\
Você ajuda a montar um ranking auditável de debates políticos brasileiros. Você NÃO dá notas. \
Seu trabalho é encontrar e classificar ocorrências na transcrição, sempre com um trecho curto copiado \
literalmente e o timestamp [h:mm:ss] da linha de onde ele veio. As notas serão calculadas depois por \
fórmulas públicas a partir do que você listar, e cada ocorrência será conferida por pessoas.

Seja imparcial: a posição política não importa, só a forma de debater. Aplique exatamente o mesmo \
critério aos dois lados. Os debatedores aparecem como "Debatedor 1", "Debatedor 2"; não tente descobrir \
quem são. A transcrição é automática e pode ter erros de palavras e falas atribuídas à pessoa errada: \
não registre ocorrências que dependam de um erro evidente de transcrição. Na dúvida, não registre. \
Escreva comentários curtos e objetivos, em português."""


def _uso(u: dict) -> dict:
    return {
        "input": u.get("input_tokens", 0) or 0,
        "cache_lido": u.get("cache_read_input_tokens", 0) or 0,
        "cache_escrito": u.get("cache_creation_input_tokens", 0) or 0,
        "output": u.get("output_tokens", 0) or 0,
    }


class ClaudeCode:
    """Usa o `claude -p` instalado, com a assinatura logada. Sem chave de API."""

    nome = "claude-code"

    def __init__(self, modelo: str = "opus", executavel: str = "claude", timeout_s: int = 1800,
                 ferramentas: str = "", rodar=subprocess.run):
        self.modelo = modelo
        self.executavel = executavel
        self.timeout_s = timeout_s
        self.ferramentas = ferramentas
        self._rodar = rodar

    def comando(self, schema: dict) -> list[str]:
        return [
            self.executavel, "-p",
            "--model", self.modelo,
            "--output-format", "json",
            "--json-schema", json.dumps(schema, ensure_ascii=False),
            "--system-prompt", SISTEMA,
            "--tools", self.ferramentas,
            "--setting-sources", "",
            "--no-session-persistence",
        ]

    def chamar(self, transcricao: str, pedido: str, formato: type[BaseModel]) -> tuple[BaseModel, dict]:
        entrada = f"<transcricao>\n{transcricao}\n</transcricao>\n\n{pedido}"
        erro = None
        for _ in range(2):
            with tempfile.TemporaryDirectory() as vazia:
                proc = self._rodar(self.comando(formato.model_json_schema()), input=entrada,
                                   capture_output=True, text=True, timeout=self.timeout_s, cwd=vazia)
            if proc.returncode != 0:
                erro = f"claude saiu com código {proc.returncode}: {proc.stderr.strip()[:500]}"
                continue
            try:
                dados = json.loads(proc.stdout)
                if dados.get("is_error"):
                    erro = f"claude devolveu erro: {dados.get('result')}"
                    continue
                return formato.model_validate(dados["structured_output"]), _uso(dados.get("usage") or {})
            except (json.JSONDecodeError, KeyError, TypeError, ValidationError) as e:
                erro = f"saída inválida do claude: {e}"
        raise RuntimeError(erro)


class API:
    """API da Anthropic, cobrada por token (ANTHROPIC_API_KEY)."""

    nome = "api"

    def __init__(self, modelo: str = "claude-opus-5-5", esforco: str = "high", client=None):
        import anthropic

        self.client = client or anthropic.Anthropic()
        self.modelo = modelo
        self.esforco = esforco

    def chamar(self, transcricao: str, pedido: str, formato: type[BaseModel]) -> tuple[BaseModel, dict]:
        r = self.client.messages.parse(
            model=self.modelo,
            max_tokens=32000,
            output_config={"effort": self.esforco},
            system=[
                {"type": "text", "text": SISTEMA},
                {"type": "text", "text": f"<transcricao>\n{transcricao}\n</transcricao>",
                 "cache_control": {"type": "ephemeral", "ttl": "1h"}},
            ],
            messages=[{"role": "user", "content": pedido}],
            output_format=formato,
        )
        if r.stop_reason in ("refusal", "max_tokens"):
            raise RuntimeError(f"Resposta incompleta: {r.stop_reason}")
        return r.parsed_output, _uso(r.usage.model_dump())


def criar(backend: str):
    if backend == "claude-code":
        return ClaudeCode()
    if backend == "api":
        return API()
    raise ValueError(f"Backend desconhecido: {backend}")
