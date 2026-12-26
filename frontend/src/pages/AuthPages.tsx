import { useRef, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, GraduationCap } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { Button, Field, Input } from '../components/common';
import { ApiError } from '../services/api/client';

function AuthShell({ title, subtitle, children }: { title: string; subtitle: string; children: React.ReactNode }) {
  return (
    <main className="flex min-h-screen items-center justify-center bg-bg px-4 py-10">
      <div className="w-full max-w-md">
        <div className="mb-6 flex items-center gap-3">
          <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary text-white" aria-hidden>
            <GraduationCap className="h-5 w-5" />
          </span>
          <div>
            <p className="font-display text-lg font-bold text-ink">CareerPilot AI</p>
            <p className="text-xs text-muted">Fresh Career Growth</p>
          </div>
        </div>
        <div className="card p-7">
          <h1 className="text-xl font-bold">{title}</h1>
          <p className="mb-5 mt-1 text-sm text-muted">{subtitle}</p>
          {children}
        </div>
      </div>
    </main>
  );
}

function PasswordInput({ id, label, register, error }: any) {
  const [show, setShow] = useState(false);
  return (
    <Field label={label} htmlFor={id} error={error}>
      <div className="relative">
        <Input id={id} type={show ? 'text' : 'password'} autoComplete={id.includes('confirm') ? 'new-password' : 'current-password'} {...register} />
        <button
          type="button"
          aria-label={show ? 'Hide password' : 'Show password'}
          className="absolute right-2 top-1/2 -translate-y-1/2 rounded-md p-1.5 text-muted hover:bg-bg"
          onClick={() => setShow((v) => !v)}
        >
          {show ? <EyeOff className="h-4 w-4" aria-hidden /> : <Eye className="h-4 w-4" aria-hidden />}
        </button>
      </div>
    </Field>
  );
}

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
});

export function LoginPage() {
  const { login, user, loading } = useAuth();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<z.infer<typeof loginSchema>>({ resolver: zodResolver(loginSchema) });

  if (!loading && user) return <Navigate to="/dashboard" replace />;

  return (
    <AuthShell title="Welcome back" subtitle="Log in to continue your career journey.">
      <form
        className="space-y-4"
        noValidate
        onSubmit={handleSubmit(async (values) => {
          setServerError(null);
          try {
            await login(values.email, values.password);
            navigate('/dashboard', { replace: true });
          } catch (e) {
            setServerError(e instanceof ApiError ? e.message : 'Login failed. Please try again.');
          }
        })}
      >
        <Field label="Email" htmlFor="email" error={errors.email?.message}>
          <Input id="email" type="email" autoComplete="email" placeholder="you@example.com" {...register('email')} />
        </Field>
        <PasswordInput id="password" label="Password" register={register('password')} error={errors.password?.message} />
        {serverError && (
          <p role="alert" className="rounded-[10px] bg-error px-3 py-2 text-sm font-medium text-red-800">
            {serverError}
          </p>
        )}
        <Button type="submit" className="w-full" loading={isSubmitting}>
          Log in
        </Button>
        <p className="text-center text-sm text-muted">
          New to CareerPilot?{' '}
          <Link to="/register" className="font-semibold text-primary hover:underline">
            Create an account
          </Link>
        </p>
      </form>
    </AuthShell>
  );
}

const registerSchema = z
  .object({
    full_name: z.string().trim().min(1, 'Full name is required'),
    email: z.string().email('Enter a valid email address'),
    password: z
      .string()
      .min(8, 'Password must be at least 8 characters')
      .refine((v) => /[A-Za-z]/.test(v) && /\d/.test(v), 'Password needs at least one letter and one digit'),
    confirm_password: z.string().min(1, 'Please confirm your password'),
  })
  .refine((v) => v.password === v.confirm_password, {
    message: 'Passwords do not match',
    path: ['confirm_password'],
  });

export function RegisterPage() {
  const { register: registerUser, user, loading } = useAuth();
  const navigate = useNavigate();
  // Synchronous ref (not state): set before the await so the user-redirect
  // below cannot win the race when AuthContext applies the new session.
  const submittedRef = useRef(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<z.infer<typeof registerSchema>>({ resolver: zodResolver(registerSchema) });

  if (submittedRef.current && user) return <Navigate to="/onboarding" replace />;
  if (!loading && user) return <Navigate to="/dashboard" replace />;

  return (
    <AuthShell title="Create your account" subtitle="Register, then complete your profile to unlock recommendations.">
      <form
        className="space-y-4"
        noValidate
        onSubmit={handleSubmit(async (values) => {
          setServerError(null);
          try {
            submittedRef.current = true;
            await registerUser(values);
            navigate('/onboarding', { replace: true });
          } catch (e) {
            submittedRef.current = false;
            setServerError(
              e instanceof ApiError && e.status === 409
                ? 'An account with this email already exists. Try logging in.'
                : e instanceof ApiError
                  ? e.message
                  : 'Registration failed. Please try again.',
            );
          }
        })}
      >
        <Field label="Full name" htmlFor="full_name" error={errors.full_name?.message}>
          <Input id="full_name" autoComplete="name" placeholder="Your full name" {...register('full_name')} />
        </Field>
        <Field label="Email" htmlFor="email" error={errors.email?.message}>
          <Input id="email" type="email" autoComplete="email" placeholder="you@example.com" {...register('email')} />
        </Field>
        <PasswordInput
          id="password"
          label="Password"
          register={register('password')}
          error={errors.password?.message}
        />
        <p className="text-xs text-muted">At least 8 characters with one letter and one digit (backend-enforced).</p>
        <PasswordInput
          id="confirm_password"
          label="Confirm password"
          register={register('confirm_password')}
          error={errors.confirm_password?.message}
        />
        {serverError && (
          <p role="alert" className="rounded-[10px] bg-error px-3 py-2 text-sm font-medium text-red-800">
            {serverError}
          </p>
        )}
        <Button type="submit" className="w-full" loading={isSubmitting}>
          Create account
        </Button>
        <p className="text-center text-sm text-muted">
          Already registered?{' '}
          <Link to="/login" className="font-semibold text-primary hover:underline">
            Log in
          </Link>
        </p>
      </form>
    </AuthShell>
  );
}
