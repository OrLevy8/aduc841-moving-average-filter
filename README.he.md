# מסנן ממוצע נע בזמן אמת (50 דגימות) על גבי מיקרו-בקר ADuC841 (ארכיטקטורת 8051)

[![Platform: ADuC841 / 8051](https://img.shields.io/badge/Platform-ADuC841%20(8051)-orange.svg)](https://www.analog.com/en/products/aduc841.html)
[![Architecture: Bare-Metal](https://img.shields.io/badge/Architecture-Bare--Metal%20C-brightgreen.svg)](#-ארכיטקטורת-המערכת)
[![DSP: Fixed-Point 50-Tap MA](https://img.shields.io/badge/DSP-Fixed--Point%2050--Tap%20MA-blue.svg)](#-מודל-מתמטי-וחשבון-נקודה-קבועה-fixed-point-dsp)
[![Timing: 5.0 kHz / 200 µs](https://img.shields.io/badge/Timing-5.0%20kHz%20%2F%20200%20%C2%B5s-purple.svg)](#-מפרט-חומרה-וכלי-פיתוח)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**[English](README.md) • [עברית](README.he.md)**

**[דגשים הנדסיים](#-דגשים-הנדסיים-מרכזיים-embedded--dsp-highlights) • [ארכיטקטורה](#-ארכיטקטורת-המערכת) • [מודל DSP](#-מודל-מתמטי-וחשבון-נקודה-קבועה-fixed-point-dsp) • [אימות וגרפי Bode](#-אימות-אנליטי-וגרפי-תגובת-תדר) • [מבנה המאגר](#-מבנה-התיקיות-במאגר) • [בנייה וצריבה](#-הוראות-בנייה-וצריבה-build--flash)**

מימוש Bare-Metal בשפת C של **מסנן ממוצע נע מעביר נמוכים (Moving Average Low-Pass Filter) בזמן אמת בעל 50 דגימות**, הרץ ישירות על גבי מיקרו-בקר **Analog Devices ADuC841** (ליבת 8051 בעלת מחזור שעון יחיד לפקודה).

המערכת דוגמת אות אנלוגי בכניסה באמצעות טריגר חומרה מטיימר ($F_s = 5000\text{ Hz}$, $T_s = 200\text{ }\mu\text{s}$), מבצעת צבירה רקורסיבית בחשבון נקודה קבועה (Fixed-Point) בסיבוכיות $O(1)$ באמצעות חוצץ מעגלי בזיכרון הפנימי המהיר (`idata`), ומשחזרת בו-זמנית שני אותות אנלוגיים דרך צמד ממירי DAC של 12 ביט להשוואה חיה באוסילוסקופ בין האות המקורי לאות המסונן.

<div align="center">
  <a href="docs/images/hardware_setup.jpg">
    <img src="docs/images/hardware_setup.jpg" alt="ערכת פיתוח ADuC841" width="620" />
  </a>
  <p><em>מערך החומרה: כרטיס הפיתוח Analog Devices ADuC841 MicroConverter SAR Evaluation Board המריץ את קושחת ה-DSP בזמן אמת</em></p>
</div>

---

## 🚀 דגשים הנדסיים מרכזיים (Embedded / DSP Highlights)

- **תזמון דטרמיניסטי בזמן אמת (Hard Real-Time):** טיימר 2 ב-Auto-reload של 16 ביט (`RCAP2 = 0xF75C`) מפעיל ישירות את המרת ה-SAR ADC בדיוק בכל $200\text{ }\mu\text{s}$ ($5.0\text{ kHz}$), ומבטל לחלוטין ריצוד (Jitter) תוכנתי (שגיאת שעון מזערית של $-0.0072\%$).
- **סיבוכיות חישובית קבועה של $O(1)$ למדגם:** מימוש רקורסיבי חכם של סכום רץ (Running Sum):
  $$S[k] = S[k-1] - x_{\text{oldest}} + x_{\text{new}}, \quad y[k] = \frac{S[k]}{50}$$
  זמן החישוב לכל מדגם קבוע לחלוטין (חיבור אחד, חיסור אחד, וחילוק שלם אחד), ללא תלות באורך המסנן ($N = 50$).
- **יציבות נומרית אינסופית (ללא סחיפת שגיאות עיגול):** שימוש בחשבון שלמים מדויק (Fixed-Point Integer) מונע לחלוטין את בעיית הקוטב השולי ($z = 1$) וסחיפת שגיאות העיגול (Drift) המאפיינת מימושים רקורסיביים בנקודה צפה (Floating-Point).
- **ניהול ומיפוי זיכרון יעיל בארכיטקטורת 8051 (`idata`):**
  - חוצץ הדגימות (100 בתים: 50 מילים של `unsigned int`) מוקצה במפורש ב-**`idata`** (RAM פנימי מהיר בכתובות `0x80`–`0xFF`), מה ששומר על מרחב ה-`data` התחתון פנוי עבור מחסנית הקריאות (Stack) ורגיסטרי העבודה.
- **ארכיטקטורת פסיקות רזה (Lean ISR):** פסיקת סיום המרת ADC (`interrupt 6`) מבצעת רק קריאה מהירה של רגיסטר הנתונים (`ADCDATA`), שמירת המדגם והדלקת דגל אירוע, כאשר כל עיבוד הנתונים מתבצע בלולאה הראשית לשמירה על שיהוי פסיקה מינימלי.
- **שחזור אות בממירי DAC כפולים:**
  - **`DAC0`:** הוצאה ישירה של אות הכניסה הגולמי (Raw Pass-Through) כערוץ ייחוס סינכרוני.
  - **`DAC1`:** הוצאת האות המסונן בזמן אמת בטווח של $0\text{ V}$ עד $V_{\text{ref}} = 2.5\text{ V}$.

---

## 📐 ארכיטקטורת המערכת

### תרשים זרימת האות (Signal Processing Pipeline)

```mermaid
flowchart LR
    A["אות אנלוגי בכניסה<br>0 עד 2.5V (ערוץ 0)"] -->|טריגר חומרה מטיימר 2| B["12-bit SAR ADC<br>Fs = 5.0 kHz"]
    B -->|פסיקת ADC ISR| C["חוצץ מעגלי<br>(50 מילים ב-idata)"]
    C -->|עדכון סכום רץ O(1)| D["מנוע ממוצע נע<br>Sum = Sum - Old + New"]
    B -->|מעבר ישיר| E["DAC0: אות גולמי<br>(ערוץ 1 באוסילוסקופ)"]
    D -->|אות מסונן| F["DAC1: אות מסונן<br>(ערוץ 2 באוסילוסקופ)"]
    E --> G["אוסילוסקופ / DSO"]
    F --> G
```

---

## 🔬 מודל מתמטי וחשבון נקודה קבועה (Fixed-Point DSP)

### משוואת הפרשים והתמרת Z

המסנן מממש משוואת ממוצע נע באורך חלון של $N = 50$ דגימות:

$$y[k] = \frac{1}{N} \sum_{\ell=0}^{N-1} x[k-\ell] = y[k-1] + \frac{x[k] - x[k-N]}{N}, \quad N = 50$$

במישור Z:

$$H(z) = \frac{1}{N} \frac{1 - z^{-N}}{1 - z^{-1}}, \quad z \neq 0, 1$$

הערכת התגובה על מעגל היחידה $z = e^{j 2\pi f / F_s}$:

$$|H(f)| = \left| \frac{\sin(\pi f N / F_s)}{N \sin(\pi f / F_s)} \right|$$

- **הגבר DC:** $\lim_{z \to 1} H(z) = 1.000\text{ V/V}$ ($0.0\text{ dB}$).
- **תדר ברך / חצי הספק (-3dB):** $f_{-3\text{dB}} \approx \frac{0.443}{N} F_s \approx \mathbf{44.3\text{ Hz}}$.
- **אפס תמסורת ראשון (Notch):** $f_{\text{null}} = \frac{F_s}{N} = \frac{5000}{50} = \mathbf{100.0\text{ Hz}}$ (הנחתה מוחלטת לרעש אדווה מיושר של רשת החשמל).
- **שיהוי קבוצה ליניארי (Group Delay):** שיהוי קבוע של $\tau_g = \frac{N-1}{2} T_s = 24.5 \times 0.2\text{ ms} = \mathbf{4.90\text{ ms}}$ (ללא עיוות פאזה בתחום המעבר).

---

## 📊 אימות אנליטי וגרפי תגובת תדר

### עקום תגובת תדר (Bode Plot)

<div align="center">
  <a href="docs/images/00_moving_average_bode_plot.png">
    <img src="docs/images/00_moving_average_bode_plot.png" alt="עקום תגובת תדר" width="780" />
  </a>
  <p><em>איור 1: עקום תגובת התדר (הגבר ב-dB, הגבר ליניארי ופאזה) המדגים את תדר הקיטעון ב-44.3Hz ואת אפסי התמסורת במכפלות של 100Hz</em></p>
</div>

### תגובה להלם ולמדרגה

<div align="center">
  <a href="docs/images/01_step_response_and_impulse.png">
    <img src="docs/images/01_step_response_and_impulse.png" alt="תגובה להלם ולמדרגה" width="780" />
  </a>
  <p><em>איור 2: תגובה להלם h[n] = 1/50 ותגובה למדרגה המגיעה למצב מתמיד תוך בדיוק 50 דגימות (10.0ms)</em></p>
</div>

### מישור Z ויציבות נומרית

<div align="center">
  <table width="100%">
    <tr>
      <td width="50%" align="center">
        <a href="docs/images/02_pole_zero_zplane.png">
          <img src="docs/images/02_pole_zero_zplane.png" alt="מישור Z" width="370" />
        </a>
        <br><em>איור 3: 49 אפסים על מעגל היחידה וביטול קוטב-אפס ב-z = 1</em>
      </td>
      <td width="50%" align="center">
        <a href="docs/images/03_comparison_float_vs_fixed.png">
          <img src="docs/images/03_comparison_float_vs_fixed.png" alt="השוואת יציבות" width="370" />
        </a>
        <br><em>איור 4: יציבות מוחלטת בחשבון שלמים לעומת סחיפת נקודה צפה</em>
      </td>
    </tr>
  </table>
</div>

---

## 📋 סיכום נתוני ביצועים

| פרמטר | דרישת מפרט | ערך אנליטי / מתוכנן | סטטוס |
| :--- | :--- | :---: | :---: |
| **תדר גביש ($F_{\text{osc}}$)** | $11.0592\text{ MHz}$ | $11,059,200\text{ Hz}$ | תקין |
| **קצב דגימה ($F_s$)** | $5000\text{ Hz}$ ($T_s = 200\text{ }\mu\text{s}$) | $4999.64\text{ Hz}$ (שגיאה של $-0.0072\%$) | **מאומת** |
| **ערך טעינה לטיימר 2 (`RCAP2`)** | $65536 - 2212$ | `0xF75C` ($63324$) | **מאומת** |
| **אורך המסנן ($N$)** | 50 דגימות (דרישת שנת 2026 בספר) | 50 מילים בזיכרון `idata` | **מאומת** |
| **תדר חצי הספק ($f_{-3\text{dB}}$)** | $\approx 44.3\text{ Hz}$ | $44.3\text{ Hz}$ | **מאומת** |
| **אפס תמסורת ראשון** | $100.0\text{ Hz}$ ($F_s / N$) | הנחתת Notch תיאורטית של $-\infty\text{ dB}$ | **מאומת** |
| **שיהוי קבוצה ליניארי** | 24.5 דגימות | $4.90\text{ ms}$ | **מאומת** |
| **סיבוכיות אלגוריתמית** | $O(1)$ לכל דגימה | חיבור אחד, חיסור אחד, חילוק אחד | **מאומת** |
| **הגבר DC** | $1.000\text{ V/V}$ ($0.0\text{ dB}$) | $0.0\text{ dB}$ שימור רמת DC מלא | **מאומת** |

*לעיון בדוח ההנדסי המלא, גזירות מתמטיות וניתוח רגיסטרי החומרה, ראו את [דוח האימות המלא](docs/MOVING_AVERAGE_VERIFICATION_REPORT.md).*

---

## 📁 מבנה התיקיות במאגר

```text
├── project.uvproj        # קובץ פרויקט עבור Keil µVision (מוכן לקומפילציה)
├── src/
│   ├── main.c               # נקודת כניסה ראשית, לולאת עיבוד וחישוב ממוצע נע
│   ├── circular_buffer.c    # מימוש חוצץ מעגלי ב-O(1) בזיכרון idata
│   ├── circular_buffer.h    # מבנה struct buffer, הגדרת FILTER_LENGTH וחתימות API
│   ├── peripherals.c        # אתחול טיימר 2, ADC, צמד DACs ופסיקת ADC
│   └── peripherals.h        # הגדרות SFRs וחתימות פונקציות פריפריה
├── scripts/
│   ├── moving_average_design.py # סקריפט Python לסימולציה והפקת גרפי תגובת תדר
│   ├── generate_peripherals.py  # סקריפט עזר לייצור קבצי תשתית פריפריה
│   └── requirements.txt         # תלויות פייתון
├── docs/
│   ├── images/              # גרפי תגובת תדר, מישור Z ותמונות חומרה
│   └── MOVING_AVERAGE_VERIFICATION_REPORT.md # דוח הנדסי מפורט ומעמיק
├── LICENSE                  # רישיון MIT
├── requirements.txt         # הגדרת תלויות פייתון ראשית
├── README.md                # תיעוד באנגלית
└── README.he.md             # תיעוד בעברית
```

---

## 🛠️ מפרט חומרה וכלי פיתוח

| פרמטר | מפרט |
| :--- | :--- |
| **מיקרו-בקר** | Analog Devices ADuC841 (ליבת 8052 מהירה, עד 16.78MHz) |
| **תדר גביש** | גביש חיצוני $11.0592\text{ MHz}$ |
| **ממיר ADC** | SAR ADC של 12 ביט, מופעל בחומרה ע"י גלישת טיימר 2 (`ADCCON1 = 0xBA`) |
| **ממיר DAC** | צמד ממירי מתח 12 ביט (`DACCON = 0x1F`, טווח $0\text{ V}$ עד $V_{\text{ref}} = 2.5\text{ V}$) |
| **סביבת פיתוח / מהדר** | Keil µVision IDE V5 / מהדר Keil C51 |
| **מודל זיכרון** | Small model עם הקצאה מפורשת של החוצץ ב-`idata` |
| **סקריפט סימולציה** | Python 3 עם חבילות NumPy, SciPy ו-Matplotlib |

---

## 🚀 הוראות בנייה וצריבה (Build & Flash)

### 1. הפעלת סימולציית Python והפקת גרפים
בכדי לאמת את תגובת התדר ולהפיק מחדש את גרפי ה-Bode ברזולוציה גבוהה:
```bash
pip install -r requirements.txt
python scripts/moving_average_design.py
```

### 2. קומפילציה ובנייה ב-Keil µVision
1. פתחו את הקובץ `project.uvproj` בתוכנת **Keil µVision**.
2. בחרו בתפריט **Project -> Build Target** (או לחצו על `F7`).
3. ודאו שהבנייה מסתיימת בהצלחה: `0 Error(s), 0 Warning(s)`.
4. צרבו את קובץ ה-`.hex` שנוצר אל כרטיס הפיתוח של ADuC841 באמצעות תוכנת WSD (Windows Serial Downloader).
