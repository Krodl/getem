"""Entry point for the getem CLI."""
from getem.tui.app import GetemApp


def main() -> None:
    app = GetemApp()
    app.run()


if __name__ == "__main__":
    main()
