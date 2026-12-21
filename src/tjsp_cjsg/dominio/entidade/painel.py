"""O contador do site: o que a página inicial conta e de onde a visita veio. O painel que lê fica no repositório jurisbusca-dashboard."""

# Eventos que o site manda. O cadastro, a confirmação, o checkout e o pagamento a função já sabe.
EVENTOS = ("visita", "comecar", "entrar", "planos")

CANAIS = ("direto", "google", "bing", "instagram", "facebook", "linkedin", "whatsapp", "x", "youtube", "chatgpt", "outro")

# O contador do dia some depois de um ano.
GUARDA_EVENTO = 400 * 24 * 60 * 60
