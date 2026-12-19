from datetime import datetime, date
import pandas as pd
from src.constants import Sheet, CaseLanguage
from typing import Any


class PandasDataRepository:
    def __init__(self) -> None:
        self.sheets = None
        self.errors = []

    def clear_errors(self):
        self.errors = []

    def read_all_sheets(self, target_sheets: list[str], file_path: str):
        self.sheets = pd.read_excel(file_path, sheet_name=target_sheets)

    def get_person(self, person: int | str) -> Any | None:
        base_2 = self.sheets[Sheet.BASE_2.value]
        columns_names = base_2.columns.tolist()

        if type(person) is int:
            result = base_2[base_2[columns_names[1]] == person]
        elif type(person) is str:
            result = base_2[base_2[columns_names[2]] == person]
        else:
            return None

        if not result.empty:
            return result.iloc[0]
        else:
            return None

    def get_order_number_by_date(self, date: datetime.date) -> int | None:
        declension_sheet = self.sheets[Sheet.DECLENSION.value]
        result = declension_sheet[declension_sheet["дата"].dt.date == date]

        if not result.empty:
            return int(result.iloc[0]["№ наказу"])
        else:
            return None

    def get_overdue_leave(self) -> dict | None:
        leave_sheet = self.sheets[Sheet.LEAVE.value]
        now = datetime.now()

        leave_sheet["00:00:00.1"] = pd.to_datetime(
            leave_sheet["00:00:00.1"],
            format="%d.%m.%Y",
            errors="coerce",
        )

        result = leave_sheet[
            (leave_sheet["Unnamed: 0"].notna()) &
            (leave_sheet["Unnamed: 22"].isna()) &
            (leave_sheet["00:00:00.1"].dt.date <= now.date())
        ]

        if not result.empty:
            return result
        else:
            return None

    def get_overdue_vlk(self):
        hv_sheet = self.sheets[Sheet.HV.value]
        now = datetime.now()

        hv_sheet["Unnamed: 12"] = pd.to_datetime(
            hv_sheet["Unnamed: 12"],
            format="%d.%m.%Y",
            errors="coerce",
        )

        result = hv_sheet[
            (hv_sheet["Unnamed: 28"].notna()) &
            (hv_sheet["Unnamed: 12"].dt.date <= now.date())
        ]

        if not result.empty:
            return result
        else:
            return None

    def get_overdue_business_trips(self):
        bt_sheet = self.sheets[Sheet.VIDR.value]
        now = datetime.now()

        bt_sheet[bt_sheet.columns[24]] = pd.to_datetime(
            bt_sheet[bt_sheet.columns[24]],
            format="%d.%m.%Y",
            errors="coerce",
        )

        result = bt_sheet[
            (bt_sheet[bt_sheet.columns[0]].notna()) &
            (bt_sheet[bt_sheet.columns[25]].isna()) &
            (bt_sheet[bt_sheet.columns[24]].dt.date <= now.date())
        ]

        if not result.empty:
            return result
        else:
            return None
    
    def get_tvo(self, oder_number: str, order_date: date):
        order_in_processing_sheet = self.sheets[Sheet.ORDER_IN_PROCESSING.value]
        columns_names = order_in_processing_sheet.columns.tolist()

        order_in_processing_sheet[columns_names[12]] = pd.to_datetime(
            order_in_processing_sheet[columns_names[12]],
            format="%d.%m.%Y",
            errors="coerce",
        )

        result = order_in_processing_sheet[
            (order_in_processing_sheet[columns_names[0]].notna()) &
            (order_in_processing_sheet[columns_names[11]].astype(str) == oder_number) &
            (order_in_processing_sheet[columns_names[12]].dt.year == order_date.year) &
            (order_in_processing_sheet[columns_names[4]] == "ТВО") &
            (order_in_processing_sheet[columns_names[5]] == "початок")
        ]

        if not result.empty:
            return result
        else:
            return None

    def get_rank_case(
        self,
        rank_str: str,
        case_language: CaseLanguage,
    ) -> str:
        declension_sheet = self.sheets[Sheet.DECLENSION.value]
        tag_contract = " військової служби за контрактом"
        if tag_contract in rank_str:
            rank_str = rank_str.replace(tag_contract, "")

        result = declension_sheet[declension_sheet["Звання називний"].str.strip() == rank_str.strip()]

        if result.empty:
            self.errors.append(f"Звання не знайдено для аргумента {rank_str=}")
            return "!!!ЗВАННЯ НЕ ЗНАЙДЕНО!!!"

        if case_language == CaseLanguage.ACCUSATIVE:
            return result["✪ вибери!"].iloc[0]
        elif case_language == CaseLanguage.DATIVE:
            return result["Звання давальний"].iloc[0]

    def get_full_name_case(
        self,
        person: int | str,
        case_language: CaseLanguage,
    ) -> str:
        person = self.get_person(person)

        if person is None:
            self.errors.append(f"ПІБ не знайдено для аргумента {person=}")
            return "!!!ПІБ НЕ ЗНАЙДЕНИЙ!!!"

        if case_language == CaseLanguage.ACCUSATIVE:
            return person.iloc[111]
        elif case_language == CaseLanguage.DATIVE:
            return person.iloc[105]

    def get_position_case(
        self,
        position_str: str,
        case_language: CaseLanguage,
        param_name: str = "Повна посада",
    ) -> str:
        sh_sheet = self.sheets[Sheet.SH.value]
        result = sh_sheet[sh_sheet[param_name].str.strip() == position_str.strip()]

        if result.empty:
            self.errors.append(f"Посада не знайдено для аргумента {position_str=}")
            return "!!!ПОСАДА НЕ ЗНАЙДЕНА!!!"

        if case_language == CaseLanguage.ACCUSATIVE:
            return result["знахідний (без в/ч)"].iloc[0]
        elif case_language == CaseLanguage.DATIVE:
            return result["давальний (без в/ч)"].iloc[0]


    def get_rank_full_name_position_case(
        self,
        rank_str: str,
        person: int,
        position_str: str,
        case_language: CaseLanguage,
    ):
        rank = self.get_rank_case(rank_str, case_language)
        full_name = self.get_full_name_case(person, case_language)
        position = self.get_position_case(position_str, case_language)
        return rank, full_name, position

    def get_overdue_daily_field_food_kits(self):
        dffk_sheet = self.sheets[Sheet.DFFK.value]
        now = datetime.now()

        dffk_sheet["1899-12-29 00:00:00.2"] = pd.to_datetime(
            dffk_sheet["1899-12-29 00:00:00.2"],
            format="%d.%m.%Y",
            errors="coerce",
        )

        columns_names = dffk_sheet.columns.tolist()
        dffk_sheet[columns_names[1]] = dffk_sheet[columns_names[1]].astype(str)

        result = dffk_sheet[
            (dffk_sheet[columns_names[1]] == "В СТРОЮ") &
            (dffk_sheet["Unnamed: 19"].notna()) &
            (dffk_sheet["1899-12-29 00:00:00.2"].dt.date <= now.date())
        ]

        if not result.empty:
            return result
        else:
            return None

    def get_signatories(self):
        declension_sheet = self.sheets[Sheet.DECLENSION.value]

        col = "Пятка Наказу на сьогодні"

        empty_rows = declension_sheet[col].isna() | declension_sheet[col].astype(str).str.strip().eq("")

        if empty_rows.any():
            declension_sheet = declension_sheet.iloc[:empty_rows.idxmax()]

        declension_sheet = declension_sheet.iloc[1:]

        signatories = []

        for _, row in declension_sheet.iterrows():
            signatories.append(
                {
                    "PIB": row["Unnamed: 89"],
                    "RANK": row["Unnamed: 88"],
                    "ORGANIZATION_NAME_OPEN": row["Unnamed: 87"],
                    "ORGANIZATION_NAME": row["Unnamed: 86"],
                    "TVO": row["Unnamed: 85"],
                    "POSITION_INDEX": row["Пятка Наказу на сьогодні"]

                }
            )
        return signatories

def get_pandas_data_repository(file_path: str) -> PandasDataRepository:
    pandas_data_repository = PandasDataRepository()
    pandas_data_repository.read_all_sheets(
        file_path=file_path,
        target_sheets=[
            Sheet.ARROWS.value,
            Sheet.DECLENSION.value,
            Sheet.LEAVE.value,
            Sheet.BASE_2.value,
            Sheet.SH.value,
            Sheet.HV.value,
            Sheet.DFFK.value,
            Sheet.VIDR.value,
            Sheet.ORDER_IN_PROCESSING.value,
        ]
    )
    return pandas_data_repository
