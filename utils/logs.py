import logging


def configure_logging() -> None:
    logging.basicConfig(
        filename="discord.log",
        level=logging.INFO,
        format="%(asctime)s:%(levelname)s:%(name)s: %(message)s",
        encoding="utf-8",
        filemode="w",
    )
