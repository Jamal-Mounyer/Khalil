import { Component, Input, Output, EventEmitter, OnChanges, SimpleChanges } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { Course } from '../../services/learning-content.service';

@Component({
  selector: 'app-new-learning-path',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './new-learning-path.component.html',
  styleUrl: './new-learning-path.component.css'
})
export class NewLearningPathComponent implements OnChanges {
  @Input() show = false;
  @Input() isEditing = false;
  @Input() course: Course = { title: '', description: '', url: '', type: 'video' };

  @Output() save = new EventEmitter<Course>();
  @Output() cancel = new EventEmitter<void>();

  form: Course = { title: '', description: '', url: '', type: 'video' };

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['course'] && this.course) {
      this.form = { ...this.course };
    }
  }

  onSave(): void {
    if (this.form.title.trim()) {
      this.save.emit(this.form);
      this.resetForm();
    }
  }

  onCancel(): void {
    this.cancel.emit();
    this.resetForm();
  }

  private resetForm(): void {
    this.form = { title: '', description: '', url: '', type: 'video' };
  }
}
