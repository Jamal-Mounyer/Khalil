import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { AuthService } from '../../services/auth.service';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-forgot-password',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  templateUrl: './forgot-password.component.html',
  styleUrl: './forgot-password.component.css'
})
export class ForgotPasswordComponent implements OnInit {
  authForm: FormGroup;
  token: string | null = null;
  isSubmitting = false;
  errorMessage: string = '';
  successMessage: string = '';

  constructor(
    private fb: FormBuilder,
    private authService: AuthService,
    private route: ActivatedRoute,
    private router: Router
  ) {
    // Initialize with a default structure to avoid template errors
    this.authForm = this.fb.group({
      email: [''],
      password: [''],
      confirmPassword: ['']
    });
  }

  ngOnInit(): void {
    this.token = this.route.snapshot.queryParamMap.get('token');
    
    if (this.token) {
      // Mode: Reset Password
      this.authForm = this.fb.group({
        password: ['', [Validators.required, Validators.minLength(8)]],
        confirmPassword: ['', [Validators.required]]
      }, { validator: this.passwordMatchValidator });
    } else {
      // Mode: Forgot Password (Request Link)
      this.authForm = this.fb.group({
        email: ['', [Validators.required, Validators.pattern(/^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/)]]
      });
    }
  }

  passwordMatchValidator(g: FormGroup) {
    return g.get('password')?.value === g.get('confirmPassword')?.value
      ? null : { 'mismatch': true };
  }

  onSubmit() {
    if (this.authForm.invalid) return;

    this.isSubmitting = true;
    this.errorMessage = '';
    this.successMessage = '';

    if (this.token) {
      // Call Reset Password API
      this.authService.resetPassword({ 
        token: this.token, 
        new_password: this.authForm.value.password 
      }).subscribe({
        next: () => {
          this.isSubmitting = false;
          this.successMessage = 'Password reset successfully! Redirecting...';
          setTimeout(() => this.router.navigate(['/signin']), 3000);
        },
        error: (err) => {
          this.isSubmitting = false;
          this.errorMessage = err.error?.error || 'Failed to reset password.';
        }
      });
    } else {
      // Call Forgot Password API
      this.authService.forgotPassword({ email: this.authForm.value.email }).subscribe({
        next: () => {
          this.isSubmitting = false;
          this.successMessage = 'Instructions have been sent to your email.';
        },
        error: (err) => {
          this.isSubmitting = false;
          this.errorMessage = err.error?.message || 'Failed to send reset link.';
        }
      });
    }
  }
}
