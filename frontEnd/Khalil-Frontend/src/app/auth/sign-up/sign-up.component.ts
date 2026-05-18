import { Component } from '@angular/core';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-sign-up',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './sign-up.component.html',
  styleUrl: './sign-up.component.css'
})
export class SignUpComponent {
  signupForm: FormGroup;
  errorMessage: string = '';
  successMessage: string = '';

  constructor(
    private fb: FormBuilder,
    private authService: AuthService,
    private router: Router
  ) {
    this.signupForm = this.fb.group({
      firstName: ['', Validators.required],
      middleName: [''],
      lastName: ['', Validators.required],
      username: ['', [Validators.required, Validators.minLength(3), Validators.pattern('^[a-zA-Z0-9_]+$')]],
      email: ['', [Validators.required, Validators.email]],
      phone: ['', [Validators.required, Validators.pattern('^[0-9+ ]*$')]],
      gender: ['', Validators.required],
      dob: ['', [Validators.required, this.ageValidator]],
      password: ['', [
        Validators.required,
        Validators.minLength(8),
        Validators.pattern(/^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])(?=.*[@$!%*?&#])[A-Za-z\d@$!%*?&#]{8,}$/)
      ]],
      confirmPassword: ['', Validators.required]
    }, { validator: this.passwordMatchValidator });
  }

  passwordMatchValidator(g: FormGroup) {
    return g.get('password')?.value === g.get('confirmPassword')?.value
      ? null : { 'mismatch': true };
  }

  ageValidator(control: any) {
    if (!control.value) return null;
    const dob = new Date(control.value);
    const today = new Date();
    let age = today.getFullYear() - dob.getFullYear();
    const m = today.getMonth() - dob.getMonth();
    if (m < 0 || (m === 0 && today.getDate() < dob.getDate())) {
        age--;
    }
    return age >= 15 ? null : { 'underage': true };
  }

  onSubmit() {
    if (this.signupForm.valid) {
      this.authService.signUp(this.signupForm.value).subscribe({
        next: (response) => {
          console.log('Signup success:', response);
          this.successMessage = 'Account created successfully!';
          this.authService.signIn({
            username: this.signupForm.value.username,
            password: this.signupForm.value.password
          }).subscribe({
            next: () => {
              this.router.navigate(['/']);
            },
            error: (loginErr) => {
              console.error('Auto-login failed:', loginErr);
              this.router.navigate(['/signin']);
            }
          });
        },
        error: (error) => {
          console.error('Signup error:', error);
          if (error.error && typeof error.error === 'object') {
            this.errorMessage = Object.entries(error.error)
              .map(([field, errors]) => {
                const fieldName = field.charAt(0).toUpperCase() + field.slice(1).replace('_', ' ');
                return `${fieldName}: ${Array.isArray(errors) ? errors.join(', ') : errors}`;
              })
              .join(' | ');
          } else {
            this.errorMessage = 'An error occurred during sign up.';
          }
        }
      });
    }
  }
}

