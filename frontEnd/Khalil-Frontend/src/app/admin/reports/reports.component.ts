import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpHeaders } from '@angular/common/http';

export interface Report {
  id: number;
  created_by: number | null;
  created_at: string;
  type: string;
  title: string;
  content: string;
}

@Component({
  selector: 'app-reports',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './reports.component.html',
  styleUrl: './reports.component.css'
})
export class ReportsComponent implements OnInit {
  private apiUrl = 'http://127.0.0.1:8000/api/report/';

  reports: Report[] = [];
  filteredReports: Report[] = [];
  isLoading = true;
  error: string | null = null;

  selectedReport: Report | null = null;
  showDeleteConfirm = false;
  reportToDelete: number | null = null;

  selectedTypes: string[] = [];

  reportTypes = [
    { value: 'spam', label: 'Spam' },
    { value: 'inappropriate content', label: 'Inappropriate Content' },
    { value: 'Hate speech / discrimination', label: 'Hate Speech' },
    { value: 'Impersonation', label: 'Impersonation' },
    { value: 'Account hacking', label: 'Account Hacking' },
    { value: 'Inappropriate profile information', label: 'Inappropriate Profile' },
    { value: 'bug', label: 'Bug Report' },
    { value: 'Performance issues', label: 'Performance Issues' },
    { value: 'Feature request', label: 'Feature Request' },
    { value: 'other', label: 'Other' },
  ];

  typeCategoryMap: { [key: string]: string } = {
    'spam': 'user',
    'inappropriate content': 'user',
    'Hate speech / discrimination': 'user',
    'Impersonation': 'user',
    'Account hacking': 'user',
    'Inappropriate profile information': 'user',
    'bug': 'system',
    'Performance issues': 'system',
    'Feature request': 'system',
    'other': 'system',
  };

  constructor(private http: HttpClient) {}

  private getAuthHeaders(): { headers: HttpHeaders } {
    const token = localStorage.getItem('access_token');
    return {
      headers: new HttpHeaders({ 'Authorization': `Bearer ${token}` })
    };
  }

  ngOnInit(): void {
    this.loadReports();
  }

  loadReports(): void {
    this.isLoading = true;
    this.error = null;

    let url = this.apiUrl;
    if (this.selectedTypes.length > 0) {
      const params = this.selectedTypes.map(t => `type=${encodeURIComponent(t)}`).join('&');
      url += `?${params}`;
    }

    this.http.get<Report[]>(url, this.getAuthHeaders()).subscribe({
      next: (data) => {
        this.reports = data;
        this.filteredReports = data;
        this.isLoading = false;
      },
      error: (err) => {
        this.error = 'Failed to load reports. Make sure you have admin permissions.';
        this.isLoading = false;
        console.error(err);
      }
    });
  }

  toggleTypeFilter(type: string): void {
    const idx = this.selectedTypes.indexOf(type);
    if (idx >= 0) {
      this.selectedTypes.splice(idx, 1);
    } else {
      this.selectedTypes.push(type);
    }
    this.loadReports();
  }

  isTypeSelected(type: string): boolean {
    return this.selectedTypes.includes(type);
  }

  clearFilters(): void {
    this.selectedTypes = [];
    this.loadReports();
  }

  openReport(report: Report): void {
    this.selectedReport = report;
  }

  closeReport(): void {
    this.selectedReport = null;
  }

  confirmDelete(id: number): void {
    this.reportToDelete = id;
    this.showDeleteConfirm = true;
  }

  cancelDelete(): void {
    this.reportToDelete = null;
    this.showDeleteConfirm = false;
  }

  deleteReport(): void {
    if (this.reportToDelete === null) return;
    const id = this.reportToDelete;

    this.http.delete(`${this.apiUrl}${id}/`, this.getAuthHeaders()).subscribe({
      next: () => {
        this.reports = this.reports.filter(r => r.id !== id);
        this.filteredReports = this.filteredReports.filter(r => r.id !== id);
        this.showDeleteConfirm = false;
        this.reportToDelete = null;
        if (this.selectedReport?.id === id) this.selectedReport = null;
      },
      error: (err) => {
        console.error('Failed to delete report:', err);
        this.showDeleteConfirm = false;
      }
    });
  }

  getTypeLabel(type: string): string {
    return this.reportTypes.find(t => t.value === type)?.label ?? type;
  }

  getTypeCategory(type: string): string {
    return this.typeCategoryMap[type] ?? 'system';
  }

  getUserReportCount(): number {
    return this.filteredReports.filter(r => this.getTypeCategory(r.type) === 'user').length;
  }

  getSystemReportCount(): number {
    return this.filteredReports.filter(r => this.getTypeCategory(r.type) === 'system').length;
  }
}
