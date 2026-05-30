import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { AdminService } from '../../services/admin.service';
import { AuthService } from '../../services/auth.service';

import { ConfirmModalComponent } from '../../shared/confirm-modal/confirm-modal.component';

@Component({
  selector: 'app-c-users-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule, ConfirmModalComponent],
  templateUrl: './c-users-dashboard.component.html',
  styleUrl: './c-users-dashboard.component.css'
})
export class CUsersDashboardComponent implements OnInit {
  pendingRequests: any[] = [];
  reviewedRequests: any[] = [];
  certifiedUsers: any[] = [];
  usersById: Record<number, any> = {};
  currentUserUsername: string = '';
  
  activeTab: 'requests' | 'users' = 'requests';
  loading: boolean = false;
  
  rejectionReason: string = '';
  showRejectionModal: boolean = false;
  selectedRequestId: number | null = null;

  confirmModalState = {
    show: false,
    title: '',
    message: '',
    confirmText: 'Confirm',
    cancelText: 'Cancel',
    confirmBtnColor: '#ef4444',
    iconType: 'warning' as 'warning' | 'info',
    iconBgColor: '#fef2f2',
    confirmAction: null as (() => void) | null
  };

  constructor(
    private adminService: AdminService,
    private authService: AuthService
  ) {}

  ngOnInit(): void {
    this.getCurrentUser();
    this.loadData();
  }

  getCurrentUser(): void {
    this.authService.getProfile().subscribe({
      next: (profile) => {
        this.currentUserUsername = profile.username;
      },
      error: (err) => console.error('Error fetching current user:', err)
    });
  }

  loadData(): void {
    this.loading = true;
    this.adminService.getCertificationRequests('pending').subscribe({
      next: (data) => {
        this.pendingRequests = data;
        this.loading = false;
      },
      error: (err) => {
        console.error('Error fetching pending requests:', err);
        this.loading = false;
      }
    });

    this.adminService.getCertificationRequests().subscribe({
      next: (data) => {
        this.reviewedRequests = data.filter(r => r.status !== 'pending');
      }
    });

    this.loadCertifiedUsers();
  }

  loadCertifiedUsers(): void {
    this.authService.getAllUsers().subscribe({
      next: (users) => {
        this.usersById = users.reduce((acc, user) => {
          acc[user.id] = user;
          return acc;
        }, {} as Record<number, any>);
        this.certifiedUsers = users.filter(u => u.role === 'cu');
      },
      error: (err) => console.error('Error fetching certified users:', err)
    });
  }

  getReviewerUsername(request: any): string {
    if (request.reviewed_by_username) {
      return request.reviewed_by_username;
    }

    if (request.reviewed_by?.username) {
      return request.reviewed_by.username;
    }

    const reviewerId = typeof request.reviewed_by === 'number' ? request.reviewed_by : null;
    if (reviewerId && this.usersById[reviewerId]?.username) {
      return this.usersById[reviewerId].username;
    }

    return 'System';
  }

  openConfirmModal(title: string, message: string, confirmText: string, cancelText: string, action: () => void, color: string = '#ef4444', iconType: 'warning' | 'info' = 'warning', bg: string = '#fef2f2'): void {
    this.confirmModalState = {
      show: true,
      title,
      message,
      confirmText,
      cancelText,
      confirmBtnColor: color,
      iconType: iconType,
      iconBgColor: bg,
      confirmAction: action
    };
  }

  closeConfirmModal(): void {
    this.confirmModalState.show = false;
    this.confirmModalState.confirmAction = null;
  }

  onConfirmModalSubmit(): void {
    if (this.confirmModalState.confirmAction) {
      this.confirmModalState.confirmAction();
    }
    this.closeConfirmModal();
  }

  approveRequest(id: number): void {
    this.openConfirmModal(
      'Approve Request',
      'Are you sure you want to approve this certification request?',
      'Approve',
      'Cancel',
      () => {
        this.adminService.reviewCertificationRequest(id, 'approved', '', this.currentUserUsername).subscribe({
          next: () => {
            this.loadData();
            alert('Request approved successfully!');
          },
          error: (err) => alert('Error approving request: ' + (err.error?.detail || err.message))
        });
      },
      '#059669',
      'info',
      '#ecfdf5'
    );
  }

  openRejectModal(id: number): void {
    this.selectedRequestId = id;
    this.rejectionReason = '';
    this.showRejectionModal = true;
  }

  closeRejectModal(): void {
    this.showRejectionModal = false;
    this.selectedRequestId = null;
  }

  rejectRequest(): void {
    if (!this.selectedRequestId) return;
    if (!this.rejectionReason.trim()) {
      alert('Please provide a reason for rejection.');
      return;
    }

    this.adminService.reviewCertificationRequest(this.selectedRequestId, 'rejected', this.rejectionReason, this.currentUserUsername).subscribe({
      next: () => {
        this.loadData();
        this.closeRejectModal();
        alert('Request rejected.');
      },
      error: (err) => alert('Error rejecting request: ' + (err.error?.detail || err.message))
    });
  }

  downgradeUser(userId: number, username: string): void {
    this.openConfirmModal(
      'Downgrade User',
      `Are you sure you want to downgrade ${username} to a normal user? This will also remove any course chat groups they manage.`,
      'Downgrade',
      'Cancel',
      () => {
        this.adminService.downgradeUser(userId).subscribe({
          next: () => {
            this.loadCertifiedUsers();
            alert('User downgraded successfully.');
          },
          error: (err) => alert('Error downgrading user: ' + (err.error?.detail || err.message))
        });
      },
      '#ef4444',
      'warning',
      '#fef2f2'
    );
  }

  getAbsoluteUrl(relativeUrl: string): string {
    if (relativeUrl.startsWith('http')) return relativeUrl;
    return `http://127.0.0.1:8000${relativeUrl}`;
  }
}
