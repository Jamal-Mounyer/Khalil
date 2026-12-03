import { Component } from '@angular/core';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { TranslocoModule } from '@ngneat/transloco';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-sign-in',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink, TranslocoModule],
  templateUrl: './sign-in.component.html',
  styleUrl: './sign-in.component.css'
})
export class SignInComponent {
  signinForm: FormGroup;
  errorMessage: string = '';
  successMessage: string = '';
  isSubmitting: boolean = false;
  showPassword = false;


  constructor(
    private fb: FormBuilder,
    private authService: AuthService,
    private router: Router
  ) {
    this.signinForm = this.fb.group({
      username: ['', Validators.required],
      password: ['', Validators.required]
    });
  }

  onSubmit() {
    if (this.signinForm.valid) {
      this.isSubmitting = true;
      this.errorMessage = '';
      this.successMessage = '';
      console.log('SignIn data:', this.signinForm.value);
      this.authService.signIn(this.signinForm.value).subscribe({
        next: (response) => {
          console.log('Signin success:', response);
          this.successMessage = 'Logged in successfully! Redirecting...';
          setTimeout(() => {
            if (response.role === 'au' || response.role === 'admin') {
              this.router.navigate(['/admin/manage-learning-content']);
            } else {
              this.router.navigate(['/']);
            }
            this.isSubmitting = false;
          }, 400);
        },
        error: (error) => {
          console.error('Signin error:', error);
          this.isSubmitting = false;
          this.errorMessage = error.error?.detail || error.error?.message || 'Invalid username or password.';
        }
      });
    }
  }

  togglePasswordVisibility() {
    this.showPassword = !this.showPassword;
  }
}
