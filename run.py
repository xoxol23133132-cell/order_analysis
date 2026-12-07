"""Точка входа проекта."""

import logging

import config
from src.analyzer import BatchAnalyzer


def setup_logging() -> None:
    """Настраивает логирование ошибок в файл logs/errors.log."""
    config.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=config.LOG_FILE,
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
    )


def main() -> None:
    """Создаёт экземпляр анализатора и запускает пакетную обработку."""
    batch = BatchAnalyzer(
        data_dir=config.DATA_DIR,
        output_file=config.OUTPUT_FILE,
        target_status=config.TARGET_STATUS,
    )
    batch.run()


if __name__ == "__main__":
    setup_logging()
    main()