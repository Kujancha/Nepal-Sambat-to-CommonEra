# Nepal Sambat Chronology

A Python astronomical date-candidate finder for historical Nepal Sambat records, including Malla-era dates. **Selected late-Malla-era correspondences have been reproduced against reported Capuchin-era documentary dates**; the converter is *not* claimed to be independently verified for all Malla centuries or historical calendar systems.

This release does not alter the v0.4 astronomical algorithm. It adds a transparent historical concordance dataset, regression tests, and a FastAPI + Tailwind CSS web interface (`app.py` + `index.html`) alongside the legacy Gradio interface (`app_gradio.py`).

## Install / run (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[ui,dev]"
python -m pip install fastapi uvicorn
pytest -q
```

### Web interface (FastAPI + Tailwind CSS)

Start the primary web application with Uvicorn:

```powershell
uvicorn app:app --reload
```

Then open `http://127.0.0.1:8000` in your browser. Select the Nepal Sambat year, standardized month (Sanskrit/Newar labels), bright/dark fortnight (*pakṣa*), *tithi*, and optional weekday or intercalation (*adhika*) filters. Reconstructed proleptic Gregorian dates are displayed in human-readable format (e.g., `14 April 1422`) with one-click copy buttons and both card and table views.

### Legacy Gradio interface

The previous Gradio interface is preserved in `app_gradio.py` and can still be launched directly:

```powershell
python app_gradio.py
```

### Command-line interface

The CLI also accepts direct queries such as:

```powershell
nschron NS 865 Asada Krishna 6
```

Results are proleptic Gregorian.

## Historical concordances: development / calibration evidence

The following dates were introduced during the development of the algorithm (especially the year-offset and month-index fixes). They are **regression checks, not independent out-of-sample validation**. Historical descriptions and European dates were provided during research; exact source editions, inscriptions and calendar styles require archival verification.

| Source / event | NS date | Reported European date | v0.4.5 result | Status |
|---|---|---|---|---|
| Capuchin house, Kathmandu | 862 Mārga Śukla 10 | 17 Dec 1741 | 17 Dec 1741 | Exact concordance, conditional on bright-half transcription |
| Capuchin house, Patan | 874 Caitra Kṛṣṇa 6 | 12 Apr 1754 | 12 Apr 1754 | Exact concordance |
| Ranajit Malla's letter to Pope | 864 Bhādra Śukla 1 | 7 Sep 1744 | 7 Sep 1744 | Exact concordance |
| Francesco della Penna's death | 865 Āṣāḍha Kṛṣṇa 6 | 20 Jul 1745 | 20 Jul 1745 | Concordance with corrected historical date; epitaph year reading disputed |
| Jaya Prakash Malla restoration (Thyāsaphu) | 870 Caitra Kṛṣṇa 10, Friday | 30 Apr 1750 (derived from Tranquillus) | 1 May 1750, Friday | NS date and weekday match; European synchronism unresolved |
| Capuchin house, Bhaktapur | 858 Kārtika Śukla 7 | 31 Oct 1737 | No sunrise match | Unresolved; tithi 7 skipped at modeled sunrise |
| Jaya Prakash's decree | 857 Āśvina 15 (pakṣa unspecified) | 24 Oct 1737 | 23 Oct 1737 for Kṛṣṇa 15 | Unresolved (1 day), not counted as a match |

For machine-readable research notes, see `data/historical_concordances.csv`. No date-specific branches are used to force concordances.

## Model assumptions and limitations

- Swiss Ephemeris Moshier Sun/Moon positions; lunar tithi evaluated at computed Kathmandu sunrise.
- Lahiri sidereal solar ingress, amānta month identification and ordinary Kārtika-based year boundary. This is an **astronomical baseline**, not proven universal medieval practice.
- Gregorian output uses the **proleptic Gregorian** calendar. Confirm any source's Julian/Gregorian dating before interpreting a discrepancy.
- Historically variable month/intercalation rules (including possible Bhāradvāja conventions), historical mean/true solar-lunar computation, $\Delta T$, local conventions, and kṣaya months are not exhaustively reconstructed.
- Skipped/repeated tithis can occur; no-result outputs are not proof of incorrect inscriptions.
- A matching regression test demonstrates software stability, not independent proof of the historical interpretation. Additional previously unused inscriptions should be collected as a separate holdout dataset.
- Swiss Ephemeris has licensing obligations: review the applicable license before distribution.

## References / research notes

- Vanini, *Christian Settlements in Eighteen Century Nepal* gives first-hand Gregorian dates by the Capuchin and first hand NS dates.
- D. R. Regmi, *Medieval Nepal, Part IV: Select Inscriptions, 1524–1768 A.D.* and Luciano Petech, *Mediaeval History of Nepal*: both these books has a large corpus of converted dates but keep in mind  that both Regmi and Petech give dates in the Julian Calendar while this code gives it in Proleptic Gregorian, so if a date mismatch happens, check if it isn't just a Julian-Gregorian mismatch
-  Mary Shepherd Slusser, *Nepal Mandala*: historical calendar appendix.
