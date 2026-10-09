import { ChangeEvent, FormEvent, useState } from 'react';
import { AuthFormState, AuthMode, Language } from '../types/auth';
import { levelOptionsByLanguage } from '../data/translations';

type AuthFormProps = {
  language: Language;
  form: AuthFormState;
  mode: AuthMode;
  agree: boolean;
  errors: Record<string, string>;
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

export function AuthForm({
  language,
  form,
  mode,
  agree,
  errors,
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
            type="email"
            name="email"
            placeholder="you@example.com"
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
                  {showPassword ? '🙈' : '👁️'}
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
                  {showConfirmPassword ? '🙈' : '👁️'}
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
                {showPassword ? '🙈' : '👁️'}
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

        <button type="submit" className="primary-button" disabled={!isLogin && !agree}>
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
