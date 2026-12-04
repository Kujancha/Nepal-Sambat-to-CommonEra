"""FastAPI backend for historical Nepal Sambat date reconstruction."""
import json
import re
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from nschron.core import NAMES, NEWAR, convert

app = FastAPI(title='Nepal Sambat Historical Chronology')

HTML_TEMPLATE = (Path(__file__).parent / 'index.html').read_text(encoding='utf-8')

GREGORIAN_MONTHS = (
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December',
)

TITHI_NAMES = [
    'Pratipadā (Pratipada)', 'Dvitīyā (Dwitiya)', 'Tṛtīyā (Tritiya)',
    'Caturthī (Chaturthi)', 'Pañcamī (Panchami)', 'Ṣaṣṭhī (Shashthi)',
    'Saptamī (Saptami)', 'Aṣṭamī (Ashtami)', 'Navamī (Navami)',
    'Daśamī (Dashami)', 'Ekādaśī (Ekadashi)', 'Dvādaśī (Dwadashi)',
    'Trayodaśī (Trayodashi)', 'Caturdaśī (Chaturdashi)',
    'Pūrṇimā / Amāvasyā',
]

WEEKDAY_CHOICES = [
    {'label': 'Unknown / not recorded', 'value': ''},
    {'label': 'Monday / Somavāra', 'value': 'monday'},
    {'label': 'Tuesday / Maṅgalavāra', 'value': 'tuesday'},
    {'label': 'Wednesday / Budhavāra', 'value': 'wednesday'},
    {'label': 'Thursday / Bṛhaspativāra', 'value': 'thursday'},
    {'label': 'Friday / Śukravāra', 'value': 'friday'},
    {'label': 'Saturday / Śanivāra', 'value': 'saturday'},
    {'label': 'Sunday / Ādityavāra', 'value': 'sunday'},
]

META_PAYLOAD = {
    'months': [
        {'label': f'{NAMES[i]} / {NEWAR[i]}', 'value': NAMES[i]}
        for i in range(12)
    ],
    'defaultMonth': NAMES[8],
    'tithis': TITHI_NAMES,
    'weekdays': WEEKDAY_CHOICES,
}


def format_gregorian(val) -> str:
    """Format a date object or ISO string ('1422-04-14') as '14 April 1422'."""
    if hasattr(val, 'day') and hasattr(val, 'month') and hasattr(val, 'year'):
        year, month, day = val.year, val.month, val.day
    else:
        match = re.match(r'^\s*(-?\d+)-(\d{1,2})-(\d{1,2})\s*$', str(val))
        if not match:
            return str(val)
        year, month, day = int(match.group(1)), int(match.group(2)), int(match.group(3))

    if 1 <= month <= 12:
        return f'{day} {GREGORIAN_MONTHS[month - 1]} {year}'
    return str(val)


class ConvertRequest(BaseModel):
    year: int
    month: Optional[str] = None
    paksha: Literal['shukla', 'krishna'] = 'shukla'
    tithi: int = Field(ge=1, le=15)
    weekday: Optional[str] = None
    intercalary: Optional[bool] = None


@app.get('/', response_class=HTMLResponse)
def index():
    rendered = HTML_TEMPLATE.replace('__META_JSON__', json.dumps(META_PAYLOAD))
    return HTMLResponse(rendered)


@app.post('/api/convert')
def convert_date(req: ConvertRequest):
    try:
        vals = convert(
            ns_year=req.year,
            month=req.month or None,
            paksha=req.paksha,
            tithi=req.tithi,
            weekday=req.weekday or None,
            intercalary=req.intercalary,
        )
    except (ValueError, RuntimeError, OverflowError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    candidates = [
        {
            'gregorian': format_gregorian(x.gregorian),
            'iso': str(x.gregorian),
            'weekday': str(x.weekday),
            'month': str(x.month),
            'newar_month': str(x.newar_month),
            'paksha': str(x.paksha),
            'tithi': x.tithi,
            'intercalary': bool(x.intercalary),
            'solar_ingresses': str(x.solar_ingresses),
        }
        for x in vals
    ]
    return {'count': len(candidates), 'candidates': candidates}