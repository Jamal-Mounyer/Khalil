import { Component } from '@angular/core';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule, AbstractControl, ValidationErrors } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { TranslocoModule } from '@ngneat/transloco';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-sign-up',
  standalone: true,
  imports: [ReactiveFormsModule, RouterLink, TranslocoModule],
  templateUrl: './sign-up.component.html',
  styleUrl: './sign-up.component.css'
})
export class SignUpComponent {
  signupForm: FormGroup;
  errorMessage: string = '';
  successMessage: string = '';
  showPassword = false;
  showConfirmPassword = false;

  constructor(
    private fb: FormBuilder,
    private authService: AuthService,
    private router: Router
  ) {
    this.signupForm = this.fb.group({
      firstName: ['', [
        Validators.required,
        Validators.minLength(2),
        Validators.maxLength(25),
        Validators.pattern('^[a-zA-Z ]+$')
      ]],
      middleName: ['', [
        Validators.required,
        Validators.minLength(2),
        Validators.maxLength(25),
        Validators.pattern('^[a-zA-Z ]+$')
      ]],
      lastName: ['', [
        Validators.required,
        Validators.minLength(2),
        Validators.maxLength(25),
        Validators.pattern('^[a-zA-Z ]+$')
      ]],
      username: ['', [
        Validators.required,
        Validators.minLength(2),
        Validators.maxLength(20),
        Validators.pattern('^[a-zA-Z0-9_]+$')
      ]],
      email: ['', [Validators.required, Validators.email]],
      phone: ['', [
        Validators.required,
        Validators.pattern('^\\+?[0-9]{9,15}$')
      ]],
      gender: ['', Validators.required],
      dob: ['', [Validators.required, this.ageValidator.bind(this)]],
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

  ageValidator(control: AbstractControl): ValidationErrors | null {
    if (!control.value) return null;
    const dob = new Date(control.value);
    const today = new Date();
    
    const todayReset = new Date(today.getFullYear(), today.getMonth(), today.getDate());
    const dobReset = new Date(dob.getFullYear(), dob.getMonth(), dob.getDate());
    if (dobReset > todayReset) {
      return { futureDate: true };
    }

    let age = today.getFullYear() - dob.getFullYear();
    const monthDiff = today.getMonth() - dob.getMonth();
    if (monthDiff < 0 || (monthDiff === 0 && today.getDate() < dob.getDate())) {
      age--;
    }
    if (age < 10) {
      return { minAge: { requiredAge: 10, actualAge: age } };
    }
    if (age > 130) {
      return { maxAge: { maxAge: 130, actualAge: age } };
    }
    return null;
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

  togglePasswordVisibility() {
    this.showPassword = !this.showPassword;
  }

  toggleConfirmPasswordVisibility() {
    this.showConfirmPassword = !this.showConfirmPassword;
  }
}

