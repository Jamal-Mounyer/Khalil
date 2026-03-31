import { HttpClient } from '@angular/common/http';
import { Component, OnInit } from '@angular/core';
import { FooterComponent } from '../../shared/footer/footer.component';

@Component({
  selector: 'app-islamic-calnder',
  standalone: true,
  imports: [FooterComponent],
  templateUrl: './islamic-calnder.component.html',
  styleUrl: './islamic-calnder.component.css'
})
export class IslamicCalnderComponent implements OnInit {

  monthName!: string;
  year!: number;
  weekdays: string[] = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  weeks: any[][] = [];
  viewDate: Date = new Date();
  private calendarCache: Map<string, any[]> = new Map();

  constructor(private http: HttpClient) { }

  ngOnInit() {
    this.generateCalendar();
  }

  previousMonth() {
    this.viewDate.setMonth(this.viewDate.getMonth() - 1);
    this.generateCalendar();
  }

  nextMonth() {
    this.viewDate.setMonth(this.viewDate.getMonth() + 1);
    this.generateCalendar();
  }

  generateCalendar() {
    const today = new Date();
    const month = this.viewDate.getMonth();
    const monthNum = month + 1;
    this.year = this.viewDate.getFullYear();
    const cacheKey = `${this.year}-${monthNum}`;

    this.monthName = this.viewDate.toLocaleString('default', { month: 'long' });

    if (this.calendarCache.has(cacheKey)) {
      this.renderCalendar(this.calendarCache.get(cacheKey)!);
      return;
    }

    // Single API call for the entire month
    this.http.get<any>(
      `https://api.aladhan.com/v1/gToHCalendar/${monthNum}/${this.year}`
    ).subscribe(res => {
      const monthData = res.data.map((dayData: any) => {
        const filteredHolidays = dayData.hijri.holidays.filter((h: string) =>
          !h.startsWith('Urs') && !h.startsWith('Birth') && !h.startsWith('Martyrdom ')
          && !h.startsWith('Mawlid') && !h.startsWith('Veiling') && !h.startsWith("Lailat-ul-Ragha'ib") && !h.startsWith("Lailat-ul-Miraj") && !h.startsWith("Lailat-ul-Bara'at")
          && !h.startsWith("Treaty") && !h.startsWith("First")
        );

        return {
          gregorian: parseInt(dayData.gregorian.day),
          hijri: `${dayData.hijri.day} ${dayData.hijri.month.en}`,
          holiday: filteredHolidays.length ? filteredHolidays[0] : null,
          isToday:
            parseInt(dayData.gregorian.day) === today.getDate() &&
            month === today.getMonth() &&
            this.year === today.getFullYear()
        };
      });

      this.calendarCache.set(cacheKey, monthData);
      this.renderCalendar(monthData);
    });
  }

  private renderCalendar(monthData: any[]) {
    const month = this.viewDate.getMonth();
    const firstDay = new Date(this.year, month, 1).getDay();

    const allSlots = [
      ...Array(firstDay).fill(null),
      ...monthData
    ];

    this.weeks = [];
    for (let i = 0; i < allSlots.length; i += 7) {
      this.weeks.push(allSlots.slice(i, i + 7));
    }
  }
}
