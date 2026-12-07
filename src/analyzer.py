"""Модуль анализа заказов: чтение, валидация и расчёт метрик по CSV."""

import logging
import os
from pathlib import Path

import pandas as pd

import config

logger = logging.getLogger(__name__)


class OrderAnalyzer:
    """Анализирует один CSV-файл с заказами."""

    def __init__(self, filepath: str, target_status: str) -> None:
        self.filepath = filepath
        self.target_status = target_status

    def load_data(self) -> pd.DataFrame:
        """Читает CSV и проверяет структуру файла.

        Пустой файл или файл без обязательных колонок считается испорченным.
        """
        try:
            df = pd.read_csv(self.filepath)
        except pd.errors.EmptyDataError as exc:
            raise ValueError("файл пуст") from exc
        except Exception as exc:
            raise ValueError(f"файл не читается: {exc}") from exc

        if df.empty:
            raise ValueError("файл пуст")

        missing = [col for col in config.REQUIRED_COLUMNS if col not in df.columns]
        if missing:
            raise ValueError(f"отсутствуют колонки: {', '.join(missing)}")

        self.validate_data(df)
        return df

    def validate_data(self, df: pd.DataFrame) -> None:
        """Проверяет данные по правилам из config.COLUMN_RULES.

        Любое нарушение формата хотя бы в одной строке делает файл испорченным.
        """
        problems: list[str] = []

        for col, rule in config.COLUMN_RULES.items():
            if col not in df.columns:
                continue  # отсутствие колонки уже поймано в load_data

            series = df[col]
            kind = rule["type"]

            if kind == "int":
                parsed = pd.to_numeric(series, errors="coerce")
                bad = parsed.isna() | (parsed != parsed.astype("Int64"))
            elif kind == "number":
                parsed = pd.to_numeric(series, errors="coerce")
                bad = parsed.isna()
                if bad.any():
                    problems.append(
                        f"колонка '{col}': нечисловые значения, строк: {int(bad.sum())} "
                        f"(первые: {df.index[bad].tolist()[:5]})"
                    )
                    continue
                if rule.get("positive") and (parsed <= 0).any():
                    problems.append(
                        f"колонка '{col}': неположительные суммы, строк: "
                        f"{int((parsed <= 0).sum())}"
                    )
                continue
            elif kind == "date":
                bad = pd.to_datetime(
                    series, format=rule.get("format", "%Y-%m-%d"), errors="coerce"
                ).isna() & series.notna()
            elif kind == "enum":
                bad = ~series.isin(rule["allowed"]) & series.notna()
            elif kind == "code":
                bad = ~series.astype(str).str.match(r"^[A-Z]{3}$") & series.notna()
            elif kind == "text":
                if rule.get("allow_empty"):
                    bad = series.isna() & False  # пустые допустимы
                else:
                    bad = series.isna() | series.astype(str).str.strip().eq("")
            else:
                continue

            if bad.any():
                problems.append(
                    f"колонка '{col}': нарушен формат, строк: {int(bad.sum())} "
                    f"(первые: {df.index[bad].tolist()[:5]})"
                )

        if problems:
            raise ValueError("несоответствие формату: " + "; ".join(problems))

    def get_metrics(self) -> dict:
        """Возвращает метрики по заказам с целевым статусом."""
        df = self.load_data()
        target = df[df["status"] == self.target_status]

        if target.empty:
            logger.info(
                "%s: нет заказов со статусом %s", self.filepath, self.target_status
            )
            return {
                "file": os.path.basename(self.filepath),
                "total_revenue": 0.0,
                "avg_order_value": 0.0,
                "delivered_orders": 0,
            }

        return {
            "file": os.path.basename(self.filepath),
            "total_revenue": round(target["total_amount"].sum(), 2),
            "avg_order_value": round(target["total_amount"].mean(), 2),
            "delivered_orders": len(target),
        }


class BatchAnalyzer:
    """Пакетно обрабатывает все CSV-файлы в каталоге данных."""

    def __init__(
        self,
        data_dir: Path,
        output_file: Path,
        target_status: str,
    ) -> None:
        self.data_dir = Path(data_dir)
        self.output_file = Path(output_file)
        self.target_status = target_status

    def get_csv_files(self) -> list[Path]:
        """Возвращает список CSV-файлов из каталога данных."""
        if not self.data_dir.is_dir():
            raise FileNotFoundError(f"каталог данных не найден: {self.data_dir}")
        return sorted(self.data_dir.glob("*.csv"))

    def save_report(self, results: list[dict]) -> None:
        """Сохраняет сводный отчёт в CSV."""
        self.output_file.parent.mkdir(parents=True, exist_ok=True)
        report = pd.DataFrame(
            results,
            columns=["file", "total_revenue", "avg_order_value", "delivered_orders"],
        )
        report.to_csv(self.output_file, index=False)

    def run(self) -> None:
        """Обрабатывает все файлы, формирует отчёт и печатает итоги."""
        results: list[dict] = []
        processed = 0
        failed = 0

        for filepath in self.get_csv_files():
            try:
                analyzer = OrderAnalyzer(filepath, self.target_status)
                results.append(analyzer.get_metrics())
                processed += 1
            except Exception as exc:
                failed += 1
                logger.error("Ошибка обработки %s: %s", filepath, exc)
                print(
                    f"[ОШИБКА] {os.path.basename(filepath)}: {exc} "
                    f"(см. logs/errors.log)"
                )

        self.save_report(results)

        print(f"Обработано файлов: {processed}")
        print(f"Файлов с ошибками: {failed}")
        print(f"Отчёт сохранён: {self.output_file}")