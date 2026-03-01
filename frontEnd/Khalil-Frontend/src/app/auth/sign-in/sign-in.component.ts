import { Component } from '@angular/core';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { CommonModule } from '@angular/common';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-sign-in',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink, CommonModule],
  templateUrl: './sign-in.component.html',
  styleUrl: './sign-in.component.css'
})
export class SignInComponent {
  signinForm: FormGroup;
  errorMessage: string = '';
  successMessage: string = '';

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
      // Assuming authService has a signIn method, if not I might need to check.
      // Sign-up used authService.signUp.
      console.log('SignIn data:', this.signinForm.value);
      this.authService.signIn(this.signinForm.value).subscribe({
        next: (response) => {
          console.log('Signin success:', response);
          this.successMessage = 'Logged in successfully! Redirecting...';
          setTimeout(() => this.router.navigate(['/home']), 2000);
        },
        error: (error) => {
          console.error('Signin error:', error);
          this.errorMessage = error.error?.message || 'Invalid username or password.';
        }
      });
    }
  }
}
