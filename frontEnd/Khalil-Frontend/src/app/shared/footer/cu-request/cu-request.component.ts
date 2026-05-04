import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { AuthService } from '../../../services/auth.service';
import { Router } from '@angular/router';

@Component({
  selector: 'app-cu-request',
  standalone: true,
  imports: [CommonModule, FormsModule],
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
    private router: Router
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
      this.errorMessage = 'Please select a CV or Portfolio file.';
      return;
    }

    this.loading = true;
    this.successMessage = '';
    this.errorMessage = '';

    this.authService.submitCertificationRequest(this.selectedFile).subscribe({
      next: (response) => {
        this.successMessage = 'Your request has been submitted successfully! An admin will review it soon.';
        this.loading = false;
        this.selectedFile = null;
        // Optionally redirect after a delay
        setTimeout(() => this.router.navigate(['/profile']), 3000);
      },
      error: (err) => {
        console.error('Error submitting request:', err);
        this.errorMessage = err.error?.detail || 'Failed to submit request. You might already have a pending request.';
        this.loading = false;
      }
    });
  }
}
