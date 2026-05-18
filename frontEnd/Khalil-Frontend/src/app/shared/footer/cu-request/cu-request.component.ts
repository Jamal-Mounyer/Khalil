import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { AuthService } from '../../../services/auth.service';
import { Router, RouterModule } from '@angular/router';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';

@Component({
  selector: 'app-cu-request',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, RouterModule],
  templateUrl: './cu-request.component.html',
  styleUrl: './cu-request.component.css'
})
export class CuRequestComponent {
  selectedFile: File | null = null;
  loading: boolean = false;
  successMessage: string = '';
  errorMessage: string = '';

  constructor(
    private authService: AuthService,
    private router: Router,
    private transloco: TranslocoService
  ) {}

  onFileSelected(event: any): void {
    const file = event.target.files[0];
    if (file) {
      this.selectedFile = file;
      this.errorMessage = '';
    }
  }

  onSubmit(): void {
    if (!this.selectedFile) {
      this.errorMessage = this.transloco.translate('cuRequest.fileError');
      return;
    }

    this.loading = true;
    this.successMessage = '';
    this.errorMessage = '';

    this.authService.submitCertificationRequest(this.selectedFile).subscribe({
      next: (response) => {
        this.successMessage = this.transloco.translate('cuRequest.successMessage');
        this.loading = false;
        this.selectedFile = null;
        // Optionally redirect after a delay
        setTimeout(() => this.router.navigate(['/profile']), 3000);
      },
      error: (err) => {
        console.error('Error submitting request:', err);
        this.errorMessage = err.error?.detail || this.transloco.translate('cuRequest.genericError');
        this.loading = false;
      }
    });
  }
}
