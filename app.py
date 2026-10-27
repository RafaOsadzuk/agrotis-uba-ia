from src.services.agent import AgenteIA
from src.presentation.dashboard import Dashboard



class Main:
    def __init__(self, titulo):
        self.agente = AgenteIA()
        self.caminho_banco = "data/teste.db"
        self.titulo = titulo
        self.dashboard = Dashboard()


if __name__ == "__main__":
    app = Main("🌱 Agrotis FARM IA")
    app.renderizar()