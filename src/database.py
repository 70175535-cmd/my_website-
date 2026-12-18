"""SQLite persistence layer for meal analysis history and user nutrition goals."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "food_history.db"
DEFAULT_CALORIE_GOAL = 2000


class FoodDatabase:
    """Thread-safe lightweight SQLite wrapper for meal logs and user preferences."""

    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS meal_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    meal_date TEXT NOT NULL,
                    meal_type TEXT NOT NULL,
                    food_key TEXT NOT NULL,
                    food_name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    serving_grams REAL NOT NULL,
                    calories REAL NOT NULL,
                    protein_g REAL NOT NULL,
                    carbs_g REAL NOT NULL,
                    fat_g REAL NOT NULL,
                    fiber_g REAL NOT NULL DEFAULT 0,
                    recognition_source TEXT NOT NULL,
                    ai_confidence REAL,
                    notes TEXT DEFAULT ''
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS app_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO app_settings (key, value)
                VALUES ('daily_calorie_goal', ?)
                """,
                (str(DEFAULT_CALORIE_GOAL),),
            )
            conn.commit()

    def add_meal(
        self,
        *,
        food_key: str,
        food_name: str,
        category: str,
        serving_grams: float,
        calories: float,
        protein_g: float,
        carbs_g: float,
        fat_g: float,
        fiber_g: float = 0.0,
        meal_type: str = "Lunch",
        meal_date: Optional[str] = None,
        recognition_source: str = "AI",
        ai_confidence: Optional[float] = None,
        notes: str = "",
    ) -> int:
        """Insert a meal record into SQLite and return the new row ID."""
        now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        effective_date = meal_date or date.today().isoformat()

        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO meal_history (
                    created_at, meal_date, meal_type, food_key, food_name, category,
                    serving_grams, calories, protein_g, carbs_g, fat_g, fiber_g,
                    recognition_source, ai_confidence, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now_iso,
                    effective_date,
                    meal_type,
                    food_key,
                    food_name,
                    category,
                    float(serving_grams),
                    float(calories),
                    float(protein_g),
                    float(carbs_g),
                    float(fat_g),
                    float(fiber_g),
                    recognition_source,
                    float(ai_confidence) if ai_confidence is not None else None,
                    notes.strip(),
                ),
            )
            conn.commit()
            return int(cursor.lastrowid)

    def get_history_df(self) -> pd.DataFrame:
        """Return all saved meals ordered newest first as a pandas DataFrame."""
        with self._connect() as conn:
            df = pd.read_sql_query(
                """
                SELECT
                    id,
                    created_at,
                    meal_date,
                    meal_type,
                    food_key,
                    food_name,
                    category,
                    serving_grams,
                    calories,
                    protein_g,
                    carbs_g,
                    fat_g,
                    fiber_g,
                    recognition_source,
                    ai_confidence,
                    notes
                FROM meal_history
                ORDER BY meal_date DESC, created_at DESC, id DESC
                """,
                conn,
            )
        return df

    def delete_meal(self, meal_id: int) -> bool:
        """Delete a single meal record by ID."""
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM meal_history WHERE id = ?", (int(meal_id),))
            conn.commit()
            return cursor.rowcount > 0

    def clear_history(self) -> int:
        """Delete all saved meal records and return how many rows were removed."""
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM meal_history")
            conn.commit()
            return int(cursor.rowcount)

    def get_daily_summary(self, target_date: Optional[str] = None) -> Dict[str, Any]:
        """Return aggregated calorie and macro totals for a given date (defaults to today)."""
        effective_date = target_date or date.today().isoformat()
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS meal_count,
                    COALESCE(SUM(calories), 0) AS total_calories,
                    COALESCE(SUM(protein_g), 0) AS total_protein,
                    COALESCE(SUM(carbs_g), 0) AS total_carbs,
                    COALESCE(SUM(fat_g), 0) AS total_fat,
                    COALESCE(SUM(fiber_g), 0) AS total_fiber
                FROM meal_history
                WHERE meal_date = ?
                """,
                (effective_date,),
            ).fetchone()

        return {
            "date": effective_date,
            "meal_count": int(row["meal_count"]),
            "calories": round(float(row["total_calories"]), 1),
            "protein_g": round(float(row["total_protein"]), 1),
            "carbs_g": round(float(row["total_carbs"]), 1),
            "fat_g": round(float(row["total_fat"]), 1),
            "fiber_g": round(float(row["total_fiber"]), 1),
        }

    def get_daily_calorie_goal(self) -> int:
        """Retrieve user's configured daily calorie target."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value FROM app_settings WHERE key = 'daily_calorie_goal'"
            ).fetchone()
        if row is None:
            return DEFAULT_CALORIE_GOAL
        try:
            return max(500, int(float(row["value"])))
        except (TypeError, ValueError):
            return DEFAULT_CALORIE_GOAL

    def set_daily_calorie_goal(self, goal: int) -> None:
        """Persist user's daily calorie target."""
        clamped = max(500, min(10000, int(goal)))
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO app_settings (key, value)
                VALUES ('daily_calorie_goal', ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (str(clamped),),
            )
            conn.commit()
