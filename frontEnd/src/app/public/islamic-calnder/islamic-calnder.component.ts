import { HttpClient } from '@angular/common/http';
import { Component, OnDestroy, OnInit } from '@angular/core';
import { Subscription } from 'rxjs';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { FooterComponent } from '../../shared/footer/footer.component';

@Component({
  selector: 'app-islamic-calnder',
  standalone: true,
  imports: [FooterComponent, TranslocoModule],
  templateUrl: './islamic-calnder.component.html',
  styleUrl: './islamic-calnder.component.css',
})
export class IslamicCalnderComponent implements OnInit, OnDestroy {
  monthName!: string;
  year!: number;
  readonly weekdayKeys = [
    'calendar.weekdays.sun',
    'calendar.weekdays.mon',
    'calendar.weekdays.tue',
    'calendar.weekdays.wed',
    'calendar.weekdays.thu',
    'calendar.weekdays.fri',
    'calendar.weekdays.sat',
  ] as const;
  weeks: any[][] = [];
  viewDate: Date = new Date();
  private calendarCache: Map<string, any[]> = new Map();
  private langSub?: Subscription;

  constructor(
    private http: HttpClient,
    private transloco: TranslocoService,
  ) {}

  ngOnInit() {
    this.langSub = this.transloco.langChanges$.subscribe(() => {
      this.refreshMonthLabel();
    });
    this.generateCalendar();
  }

  ngOnDestroy() {
    this.langSub?.unsubscribe();
  }

  previousMonth() {
    this.viewDate.setMonth(this.viewDate.getMonth() - 1);
    this.generateCalendar();
  }

  nextMonth() {
    this.viewDate.setMonth(this.viewDate.getMonth() + 1);
    this.generateCalendar();
  }

  onLeftClick() {
    if (this.transloco.getActiveLang() === 'ar') {
      this.nextMonth();
    } else {
      this.previousMonth();
    }
  }

  onRightClick() {
    if (this.transloco.getActiveLang() === 'ar') {
      this.previousMonth();
    } else {
      this.nextMonth();
    }
  }

  private refreshMonthLabel(): void {
    const loc = this.transloco.getActiveLang() === 'ar' ? 'ar' : 'en';
    this.monthName = this.viewDate.toLocaleString(loc, { month: 'long' });
  }

  generateCalendar() {
    const today = new Date();
    const month = this.viewDate.getMonth();
    const monthNum = month + 1;
    this.year = this.viewDate.getFullYear();
    const cacheKey = `${this.year}-${monthNum}`;

    this.refreshMonthLabel();

    if (this.calendarCache.has(cacheKey)) {
      this.renderCalendar(this.calendarCache.get(cacheKey)!);
      return;
    }

    this.http
      .get<any>(`https://api.aladhan.com/v1/gToHCalendar/${monthNum}/${this.year}`)
      .subscribe((res) => {
        const monthData = res.data.map((dayData: any) => {
          const filteredHolidays = dayData.hijri.holidays.filter(
            (h: string) =>
              !h.startsWith('Urs') &&
              !h.startsWith('Birth') &&
              !h.startsWith('Martyrdom ') &&
              !h.startsWith('Mawlid') &&
              !h.startsWith('Veiling') &&
              !h.startsWith("Lailat-ul-Ragha'ib") &&
              !h.startsWith('Lailat-ul-Miraj') &&
              !h.startsWith("Lailat-ul-Bara'at") &&
              !h.startsWith('Treaty') &&
              !h.startsWith('First'),
          );

          return {
            gregorian: parseInt(dayData.gregorian.day, 10),
            hijriDay: dayData.hijri.day,
            hijriMonthNumber: dayData.hijri.month.number,
            holiday: filteredHolidays.length ? filteredHolidays[0] : null,
            isToday:
              parseInt(dayData.gregorian.day, 10) === today.getDate() &&
              month === today.getMonth() &&
              this.year === today.getFullYear(),
          };
        });

        this.calendarCache.set(cacheKey, monthData);
        this.renderCalendar(monthData);
      });
  }

  private renderCalendar(monthData: any[]) {
    const month = this.viewDate.getMonth();
    const firstDay = new Date(this.year, month, 1).getDay();

    const allSlots = [...Array(firstDay).fill(null), ...monthData];

    this.weeks = [];
    for (let i = 0; i < allSlots.length; i += 7) {
      this.weeks.push(allSlots.slice(i, i + 7));
    }
  }

  getHolidayKey(holiday: string): string {
    if (!holiday) return '';
    const knownEvents: Record<string, string> = {
      'Hajj': 'Hajj',
      'Eid-ul-Adha': 'Eid-ul-Adha',
      'Lailat-ul-Qadr': 'Lailat-ul-Qadr',
      'Eid-ul-Fitr': 'Eid-ul-Fitr',
      '1st Day of Ramadan': 'firstDayOfRamadan',
      'Beginning of the holy months': 'beginningOfHolyMonths',
      'End of the holy months': 'endOfHolyMonths',
      'Ashura': 'Ashura'
    };

    for (const [englishName, key] of Object.entries(knownEvents)) {
      if (holiday.toLowerCase().includes(englishName.toLowerCase())) {
        return key;
      }
    }
    return '';
  }
}
