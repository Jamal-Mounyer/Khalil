import { Component, EventEmitter, Input, Output } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TranslocoModule } from '@ngneat/transloco';

@Component({
  selector: 'app-course-tabs',
  standalone: true,
  imports: [CommonModule, TranslocoModule],
  templateUrl: './course-tabs.component.html',
  styleUrl: './course-tabs.component.css'
})
export class CourseTabsComponent {
  @Input() activeTab: 'explore' | 'enrolled' = 'explore';
  @Output() tabChange = new EventEmitter<'explore' | 'enrolled'>();

  onTabClick(tab: 'explore' | 'enrolled') {
    if (this.activeTab !== tab) {
      this.tabChange.emit(tab);
    }
  }
}
