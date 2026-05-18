import { Component, EventEmitter, Input, OnInit, Output } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';

@Component({
  selector: 'app-report',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule],
  templateUrl: './report.component.html',
  styleUrl: './report.component.css'
})
export class ReportComponent {
  @Input() show = true;
  @Output() closed = new EventEmitter<void>();

  isSubmitting = false;
  submitSuccess = false;
  submitError: string | null = null;

  reportForm = { type: '', title: '', content: '' };

  reportTypes = [
    { value: 'bug', key: 'bug' },
    { value: 'Performance issues', key: 'performance' },
    { value: 'Feature request', key: 'feature' },
    { value: 'spam', key: 'spam' },
    { value: 'inappropriate content', key: 'inappropriate' },
    { value: 'Hate speech / discrimination', key: 'hate' },
    { value: 'Impersonation', key: 'impersonation' },
    { value: 'Account hacking', key: 'hacking' },
    { value: 'Inappropriate profile information', key: 'profile' },
    { value: 'other', key: 'other' },
  ];

  constructor(private http: HttpClient, private transloco: TranslocoService) { }

  close(): void {
    this.submitSuccess = false;
    this.submitError = null;
    this.reportForm = { type: '', title: '', content: '' };
    this.closed.emit();
  }

  submitReport(): void {
    if (!this.reportForm.type || !this.reportForm.title.trim() || !this.reportForm.content.trim()) {
      this.submitError = this.transloco.translate('report.validationError');
      return;
    }

    this.isSubmitting = true;
    this.submitError = null;

    const token = localStorage.getItem('access_token');
    const headers = new HttpHeaders({ 'Authorization': `Bearer ${token}` });

    this.http.post('http://127.0.0.1:8000/api/report/', this.reportForm, { headers }).subscribe({
      next: () => {
        this.isSubmitting = false;
        this.submitSuccess = true;
        this.reportForm = { type: '', title: '', content: '' };
      },
      error: (err) => {
        this.isSubmitting = false;
        if (err.status === 401) {
          this.submitError = this.transloco.translate('report.sessionError');
        } else if (err.status === 403) {
          this.submitError = this.transloco.translate('report.permissionError');
        } else {
          this.submitError = this.transloco.translate('report.genericError');
        }
        console.error(err);
      }
    });
  }
}
