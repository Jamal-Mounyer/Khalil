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
  @Input() course: Course = { title: '', description: '' };

  @Output() save = new EventEmitter<{ course: Course; thumbnail_image?: File | null }>();
  @Output() cancel = new EventEmitter<void>();

  form: Course = { title: '', description: '', thumbnail_url: '' };
  selectedImageFile: File | null = null;
  imagePreview: string | null = null;

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['course'] && this.course) {
      this.form = { ...this.course };
      this.imagePreview = this.course.thumbnail_url || null;
      this.selectedImageFile = null;
    }
  }

  onSave(): void {
    if (this.form.title.trim()) {
      this.save.emit({ course: this.form, thumbnail_image: this.selectedImageFile });
      this.resetForm();
    }
  }

  onCancel(): void {
    this.cancel.emit();
    this.resetForm();
  }

  onFileSelected(event: any): void {
    const file = event.target.files?.[0];
    if (file) {
      this.selectedImageFile = file;
      const reader = new FileReader();
      reader.onload = () => {
        this.imagePreview = reader.result as string;
        this.form.thumbnail_url = this.imagePreview || '';
      };
      reader.readAsDataURL(file);
    } else {
      this.selectedImageFile = null;
      this.imagePreview = null;
      this.form.thumbnail_url = '';
    }
  }

  getImagePreview(): string | null {
    if (!this.imagePreview) return null;
    if (this.imagePreview.startsWith('http') || this.imagePreview.startsWith('data:')) {
      return this.imagePreview;
    }
    if (this.imagePreview.startsWith('/')) {
      return `http://127.0.0.1:8000${this.imagePreview}`;
    }
    return `http://127.0.0.1:8000/${this.imagePreview}`;
  }

  private resetForm(): void {
    this.form = { title: '', description: '', thumbnail_url: '' };
    this.selectedImageFile = null;
    this.imagePreview = null;
  }
}
