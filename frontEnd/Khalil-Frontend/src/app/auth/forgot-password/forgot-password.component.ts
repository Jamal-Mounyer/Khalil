import { Component } from '@angular/core';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-forgot-password',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './forgot-password.component.html',
  styleUrl: './forgot-password.component.css'
})

export class ForgotPasswordComponent {
  forgotForm: FormGroup;
  errorMessage: string = '';
  successMessage: string = '';

  constructor(
    private fb: FormBuilder,
    private authService: AuthService,
    private router: Router
  ) {
    this.forgotForm = this.fb.group({
      identity: ['', [Validators.required, Validators.pattern(/^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.com$/)]]
    });
  }

  onSubmit() {
    if (this.forgotForm.valid) {
      console.log('Forgot password request for:', this.forgotForm.value);
      this.authService.forgotPassword(this.forgotForm.value).subscribe({
        next: (response) => {
          console.log('Forgot password success:', response);
          this.successMessage = 'Password reset instructions have been sent to your email.';
          this.errorMessage = '';
          // Optional: redirect to sign-in after some time
          // setTimeout(() => this.router.navigate(['/signin']), 5000);
        },
        error: (error) => {
          console.error('Forgot password error:', error);
          this.errorMessage = error.error?.message || 'Something went wrong. Please try again.';
          this.successMessage = '';
        }
      });
    }
  }
}
