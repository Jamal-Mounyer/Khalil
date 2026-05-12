import { Component, EventEmitter, Input, OnInit, Output } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpHeaders } from '@angular/common/http';

@Component({
  selector: 'app-report',
  standalone: true,
  imports: [CommonModule, FormsModule],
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
    { value: 'bug', label: 'Report a Bug' },
    { value: 'Performance issues', label: 'Performance Issues' },
    { value: 'Feature request', label: 'Feature Request' },
    { value: 'spam', label: 'Spam' },
    { value: 'inappropriate content', label: 'Inappropriate Content' },
    { value: 'Hate speech / discrimination', label: 'Hate Speech / Discrimination' },
    { value: 'Impersonation', label: 'Impersonation' },
    { value: 'Account hacking', label: 'Account Hacking' },
    { value: 'Inappropriate profile information', label: 'Inappropriate Profile Info' },
    { value: 'other', label: 'Other' },
  ];

  constructor(private http: HttpClient) { }

  close(): void {
    this.submitSuccess = false;
    this.submitError = null;
    this.reportForm = { type: '', title: '', content: '' };
    this.closed.emit();
  }

  submitReport(): void {
    if (!this.reportForm.type || !this.reportForm.title.trim() || !this.reportForm.content.trim()) {
      this.submitError = 'Please fill in all fields before submitting.';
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
          this.submitError = 'Your session has expired. Please sign in again.';
        } else if (err.status === 403) {
          this.submitError = 'You do not have permission to submit reports at this time.';
        } else {
          this.submitError = 'Failed to submit. Please try again later.';
        }
        console.error(err);
      }
    });
  }
}
