import { Component, EventEmitter, Input, Output } from '@angular/core';
import { CommonModule } from '@angular/common';
import { TranslocoModule } from '@ngneat/transloco';

@Component({
  selector: 'app-course-card',
  standalone: true,
  imports: [CommonModule, TranslocoModule],
  templateUrl: './course-card.component.html',
  styleUrl: './course-card.component.css'
})
export class CourseCardComponent {
  @Input() course!: any;
  @Input() activeTab: 'explore' | 'enrolled' = 'explore';

  @Output() enroll = new EventEmitter<number>();
  @Output() unenroll = new EventEmitter<number>();
  @Output() startLearning = new EventEmitter<number>();

  onCardClick() {
    if (this.activeTab === 'enrolled' && this.course?.id) {
      this.startLearning.emit(this.course.id);
    }
  }

  onEnroll(event: Event) {
    event.stopPropagation();
    if (this.course?.id) {
      this.enroll.emit(this.course.id);
    }
  }

  onStart(event: Event) {
    event.stopPropagation();
    if (this.course?.id) {
      this.startLearning.emit(this.course.id);
    }
  }

  onUnenroll(event: Event) {
    event.stopPropagation();
    if (this.course?.id) {
      this.unenroll.emit(this.course.id);
    }
  }
}
