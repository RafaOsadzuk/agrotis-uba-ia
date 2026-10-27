from src.presentation.interface import Interface


class Main:
    def __init__(self, titulo):
        self.titulo = titulo
        # Passa o título para a Interface e delega a ela todas as responsabilidades
        self.tela = Interface(self.titulo)

if __name__ == "__main__":
    app = Main("🌱 Agrotis FARM IA")
    app.tela.renderizar()