# WhatsApp — notas de arquitetura (Fase 7)

O adaptador `bot/adapters/whatsapp.py` é apenas um esqueleto: nenhuma credencial
ou biblioteca não oficial é incluída neste repositório.

## Caminho recomendado: Meta WhatsApp Cloud API

1. Crie um app no [Meta for Developers](https://developers.facebook.com/),
   habilite o produto **WhatsApp** e configure o número de teste ou um número
   próprio verificado.
2. Gere `WHATSAPP_TOKEN` (token permanente) e `WHATSAPP_PHONE_NUMBER_ID`.
3. Mensagens enviadas pelo bot **após** uma interação do usuário aproveitam a
   **janela de atendimento de 24 horas** (mensagens detemplate livre).
4. Para iniciar uma conversa (ex.: o elogio diário das 08:15), é obrigatório
   usar um **template aprovado pela Meta** (`POST /{phone_number_id}/messages`
   com `type: "template"`). O texto do template precisa ser submetido e
   aprovado antes de entrar em produção.
5. Registre cada envio em `enviados` com `canal = "whatsapp"` e `chat_id` igual
   ao número do destinatário (E.164, sem `+`), reutilizando `bot/client.py`.

## Por que não usar Baileys / whatsapp-web.js / soluções não oficiais

Essas bibliotecas conectam-se via protocolo não autorizado, violam os Termos de
Serviço do WhatsApp, correm risco de bloqueio do número e expõem a conta
pessoal. Para um projeto afetivo de longo prazo, Cloud API ou Twilio (também
oficial) são os caminhos seguros.

## Variáveis previstas (quando implementado)

```text
WHATSAPP_TOKEN=
WHATSAPP_PHONE_NUMBER_ID=
WHATSAPP_TEMPLATE_NAME=elogio_diario
```
