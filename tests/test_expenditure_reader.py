import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

from fec.expenditure import ElectionKind, Stance
from fec.expenditure_reader import read_expenditures, to_expenditure

HEADER = "cand_id,cand_name,spe_id,spe_nam,ele_type,can_office_state,can_office_dis,can_office,cand_pty_aff,exp_amo,exp_date,agg_amo,sup_opp,pur,pay,file_num,amndt_ind,tran_id,image_num,receipt_dat,fec_election_yr,prev_file_num,dissem_dt"


def row(**overrides: str) -> dict[str, str]:
    base = {
        "cand_id": "S6MI00418",
        "cand_name": "EL-SAYED, ABDUL",
        "spe_id": "C00799031",
        "spe_nam": "UNITED DEMOCRACY PROJECT (UDP)",
        "ele_type": "P",
        "can_office_state": "MI",
        "can_office_dis": "00",
        "can_office": "S",
        "cand_pty_aff": "DEM",
        "exp_amo": "1000.50",
        "exp_date": "",
        "agg_amo": "1000.50",
        "sup_opp": "O",
        "pur": "MEDIA",
        "pay": "SOMEONE LLC",
        "file_num": "1",
        "amndt_ind": "N",
        "tran_id": "X1",
        "image_num": "2",
        "receipt_dat": "03-JUL-26",
        "fec_election_yr": "2026",
        "prev_file_num": "",
        "dissem_dt": "02-JUL-26",
    }
    return {**base, **overrides}


def test_reader_maps_the_filed_classification() -> None:
    expenditure = to_expenditure(row())
    assert expenditure.spender_id.value == "C00799031"
    assert expenditure.candidate_id is not None
    assert expenditure.candidate_id.value == "S6MI00418"
    assert expenditure.election is ElectionKind.PRIMARY
    assert expenditure.stance is Stance.OPPOSE
    assert expenditure.amount_cents == int(Decimal("1000.50") * 100)
    assert expenditure.date == date(2026, 7, 2)


def test_reader_falls_back_to_the_expenditure_date() -> None:
    expenditure = to_expenditure(row(dissem_dt="", exp_date="30-OCT-26"))
    assert expenditure.date == date(2026, 10, 30)


def test_reader_tolerates_a_row_with_no_candidate_or_stance() -> None:
    expenditure = to_expenditure(row(cand_id="", sup_opp=""))
    assert expenditure.candidate_id is None
    assert expenditure.stance is None


def test_read_expenditures_reads_a_headed_csv(tmp_path: Path) -> None:
    path = tmp_path / "ie.csv"
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(HEADER.split(","))
        writer.writerow(row().values())
    assert len(read_expenditures(path)) == 1
