import { ChangeEvent, FormEvent, useState } from 'react';
import { AuthFormState, AuthMode, Language } from '../types/auth';
import { levelOptionsByLanguage } from '../data/translations';

type AuthFormProps = {
  language: Language;
  form: AuthFormState;
  mode: AuthMode;
  agree: boolean;
  errors: Record<string, string>;
  isSubmitting?: boolean;
  onChange: (event: ChangeEvent<HTMLInputElement | HTMLSelectElement>) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onToggleMode: () => void;
  onAgreeChange: (checked: boolean) => void;
  labels: {
    headline: string;
    subtitle: string;
    fullName: string;
    email: string;
    password: string;
    confirm: string;
    level: string;
    terms: string;
    create: string;
    login: string;
    loginPrompt: string;
    switchToLogin: string;
    switchToRegister: string;
  };
};

function VisibilityIcon({ hidden }: { hidden: boolean }) {
  return hidden ? (
    <svg viewBox="0 0 24 24" aria-hidden="true" className="visibility-icon">
      <path d="M3 3l18 18M10.6 10.6a2 2 0 0 0 2.8 2.8M9.9 5.2A10.8 10.8 0 0 1 12 5c5.2 0 8.7 4.2 9.8 7a12.8 12.8 0 0 1-3.2 4.5M6.2 6.2C3.8 7.8 2.5 10.2 2.2 12c.7 1.8 2.2 4.2 5 5.9" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ) : (
    <svg viewBox="0 0 24 24" aria-hidden="true" className="visibility-icon">
      <path d="M2.2 12C3.3 8.8 6.8 5 12 5s8.7 3.8 9.8 7c-1.1 3.2-4.6 7-9.8 7s-8.7-3.8-9.8-7Z" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
      <circle cx="12" cy="12" r="2.8" fill="none" stroke="currentColor" strokeWidth="1.8" />
    </svg>
  );
}

export function AuthForm({
  language,
  form,
  mode,
  agree,
  errors,
  isSubmitting = false,
  onChange,
  onSubmit,
  onToggleMode,
  onAgreeChange,
  labels,
}: AuthFormProps) {
  const isLogin = mode === 'login';
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const levelOptions = levelOptionsByLanguage[language];

  return (
    <section className="auth-panel auth-panel--form">
      <div className="form-header">
        <p className="eyebrow eyebrow--dark">{isLogin ? labels.login : labels.headline}</p>
        <h2>{isLogin ? labels.login : labels.subtitle}</h2>
      </div>

      <form className="signup-form" onSubmit={onSubmit} noValidate>
        {!isLogin && (
          <label className={`field ${errors.fullName ? 'invalid' : ''}`}>
            <span>{labels.fullName}</span>
            <input
              type="text"
              name="fullName"
              placeholder="John Smith"
              autoComplete="name"
              value={form.fullName}
              onChange={onChange}
              className={errors.fullName ? 'input-error' : ''}
            />
            {errors.fullName && <small className="error-message">{errors.fullName}</small>}
          </label>
        )}

        <label className={`field ${errors.email ? 'invalid' : ''}`}>
          <span>{labels.email}</span>
          <input
            type={isLogin ? 'text' : 'email'}
            name="email"
            placeholder={isLogin ? 'you@example.com / username' : 'you@example.com'}
            autoComplete={isLogin ? 'username' : 'email'}
            value={form.email}
            onChange={onChange}
            className={errors.email ? 'input-error' : ''}
          />
          {errors.email && <small className="error-message">{errors.email}</small>}
        </label>

        {!isLogin && (
          <div className="row-fields">
            <label className={`field ${errors.password ? 'invalid' : ''}`}>
              <span>{labels.password}</span>
              <div className="password-field">
                <input
                  type={showPassword ? 'text' : 'password'}
                  name="password"
                  placeholder="Enter password"
                  autoComplete="new-password"
                  value={form.password}
                  onChange={onChange}
                  className={errors.password ? 'input-error' : ''}
                />
                <button
                  type="button"
                  className="visibility-toggle"
                  title={showPassword ? 'Hide password' : 'Show password'}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  onClick={() => setShowPassword((current) => !current)}
                >
                  <VisibilityIcon hidden={showPassword} />
                </button>
              </div>
              {errors.password && <small className="error-message">{errors.password}</small>}
            </label>

            <label className={`field ${errors.confirmPassword ? 'invalid' : ''}`}>
              <span>{labels.confirm}</span>
              <div className="password-field">
                <input
                  type={showConfirmPassword ? 'text' : 'password'}
                  name="confirmPassword"
                  placeholder="Repeat password"
                  autoComplete="new-password"
                  value={form.confirmPassword}
                  onChange={onChange}
                  className={errors.confirmPassword ? 'input-error' : ''}
                />
                <button
                  type="button"
                  className="visibility-toggle"
                  title={showConfirmPassword ? 'Hide password' : 'Show password'}
                  aria-label={showConfirmPassword ? 'Hide password' : 'Show password'}
                  onClick={() => setShowConfirmPassword((current) => !current)}
                >
                  <VisibilityIcon hidden={showConfirmPassword} />
                </button>
              </div>
              {errors.confirmPassword && (
                <small className="error-message">{errors.confirmPassword}</small>
              )}
            </label>
          </div>
        )}

        {isLogin && (
          <label className={`field ${errors.password ? 'invalid' : ''}`}>
            <span>{labels.password}</span>
            <div className="password-field">
              <input
                type={showPassword ? 'text' : 'password'}
                name="password"
                placeholder="••••••••"
                autoComplete="current-password"
                value={form.password}
                onChange={onChange}
                className={errors.password ? 'input-error' : ''}
              />
              <button
                type="button"
                className="visibility-toggle"
                title={showPassword ? 'Hide password' : 'Show password'}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                onClick={() => setShowPassword((current) => !current)}
              >
                <VisibilityIcon hidden={showPassword} />
              </button>
            </div>
            {errors.password && <small className="error-message">{errors.password}</small>}
          </label>
        )}

        {!isLogin && (
          <label className={`field ${errors.level ? 'invalid' : ''}`}>
            <span>{labels.level}</span>
            <select
              name="level"
              value={form.level}
              onChange={onChange}
              className={errors.level ? 'input-error' : ''}
            >
              {levelOptions.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
            {errors.level && <small className="error-message">{errors.level}</small>}
          </label>
        )}

        {!isLogin && (
          <label className={`checkbox-row ${errors.agree ? 'invalid' : ''}`}>
            <input
              type="checkbox"
              checked={agree}
              onChange={(event) => onAgreeChange(event.target.checked)}
            />
            <span>{labels.terms}</span>
          </label>
        )}

        {!isLogin && errors.agree && <small className="error-message error-inline">{errors.agree}</small>}

        {errors.form && <p className="error-message error-inline form-error" role="alert">{errors.form}</p>}

        <button type="submit" className="primary-button" disabled={isSubmitting || (!isLogin && !agree)}>
          {isLogin ? labels.login : labels.create}
        </button>
      </form>

      <p className="login-link">
        {labels.loginPrompt}{' '}
        <button type="button" className="link-button" onClick={onToggleMode}>
          {isLogin ? labels.switchToRegister : labels.switchToLogin}
        </button>
      </p>
    </section>
  );
}
