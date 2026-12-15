"use client";

import Image from "next/image";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import logo from "../../../public/brand/logo.png";
import {
  recoverRedirect,
  registerWithEmail,
  signInWithGoogle,
  type Session,
} from "@/lib/auth/auth-service";

const schema = z
  .object({
    first_name: z.string().trim().min(2, "Enter your first name."),
    last_name: z.string().trim().min(2, "Enter your last name."),
    email: z.string().trim().email("Enter a valid email address."),
    phone_number: z
      .string()
      .trim()
      .min(10, "Enter a valid Nigerian or international mobile number.")
      .regex(
        /^\+?[0-9\s()-]{10,20}$/,
        "Use a valid phone number.",
      ),
    password: z
      .string()
      .min(10, "Use at least 10 characters.")
      .regex(/(?=.*[A-Za-z])(?=.*\d)/, "Include a letter and a number."),
    confirm: z.string(),
    terms: z.boolean().refine(Boolean, {
      message: "Accept the Terms and Privacy Policy to continue.",
    }),
  })
  .refine((value) => value.password === value.confirm, {
    path: ["confirm"],
    message: "Passwords don’t match.",
  });

type Values = z.infer<typeof schema>;
type FieldKey =
  | "first_name"
  | "last_name"
  | "email"
  | "phone_number"
  | "password"
  | "confirm";
type InputType = "text" | "email" | "tel" | "password";

export default function Register() {
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [registeredEmail, setRegisteredEmail] = useState("");

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: {
      first_name: "",
      last_name: "",
      email: "",
      phone_number: "",
      password: "",
      confirm: "",
      terms: false,
    },
  });

  const termsAccepted = watch("terms");

  async function run(task: () => Promise<Session | null>) {
    setBusy(true);
    setMessage("");
    try {
      const session = await task();
      if (session) window.location.assign("/onboarding");
    } catch (cause) {
      setMessage(
        cause instanceof Error
          ? cause.message
          : "Sign-in could not be completed. Please try again.",
      );
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    let active = true;

    recoverRedirect()
      .then((session) => {
        if (active && session) window.location.assign("/onboarding");
      })
      .catch((cause) => {
        if (active) {
          setMessage(
            cause instanceof Error
              ? cause.message
              : "Google sign-in could not be completed.",
          );
        }
      });

    return () => {
      active = false;
    };
  }, []);

  const field = (
    key: FieldKey,
    label: string,
    type: InputType,
    autoComplete: string,
  ) => {
    const error = errors[key];
    const fieldId = `register-${key}`;
    const errorId = `${fieldId}-error`;

    return (
      <div>
        <label
          htmlFor={fieldId}
          className="block text-sm font-semibold text-[#10172a]"
        >
          {label}
        </label>
        <input
          id={fieldId}
          {...register(key)}
          type={type}
          autoComplete={autoComplete}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? errorId : undefined}
          className="field mt-1 font-normal"
        />
        {error?.message && (
          <p
            id={errorId}
            role="alert"
            className="mt-1 text-xs font-normal text-red-700"
          >
            {error.message}
          </p>
        )}
      </div>
    );
  };

  async function submit(values: Values) {
    setBusy(true);
    setMessage("");

    try {
      await registerWithEmail({
        first_name: values.first_name.trim(),
        last_name: values.last_name.trim(),
        email: values.email.trim(),
        phone_number: values.phone_number.trim(),
        password: values.password,
      });
      setRegisteredEmail(values.email.trim());
    } catch (cause) {
      setMessage(
        cause instanceof Error
          ? cause.message
          : "Your account could not be created. Please try again.",
      );
    } finally {
      setBusy(false);
    }
  }

  function continueWithGoogle() {
    if (!termsAccepted) {
      setMessage("Please accept the Terms and Privacy Policy before continuing.");
      return;
    }
    void run(signInWithGoogle);
  }

  return (
    <main className="min-h-screen bg-mist px-5 py-10 sm:py-14">
      <section className="mx-auto max-w-xl rounded-3xl border border-[#e2e5ef] bg-white p-6 shadow-sm sm:p-8">
        <Link href="/" aria-label="KobIQ home">
          <Image
            src={logo}
            alt="KobIQ home"
            className="h-9 w-auto"
            priority
          />
        </Link>

        <p className="mt-7 text-xs font-bold uppercase tracking-[0.18em] text-[#4955c2]">
          Get started
        </p>
        <h1 className="mt-2 text-3xl font-extrabold text-[#10172a]">
          Create your KobIQ account
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-[#515a70]">
          Use your preferred email address. A university email is not required.
        </p>

        {registeredEmail ? (
          <div
            className="mt-6 rounded-2xl border border-[#b8e8dc] bg-[#effbf7] p-5"
            role="status"
            aria-live="polite"
          >
            <h2 className="font-bold text-[#075e52]">
              Check your inbox to verify your email
            </h2>
            <p className="mt-2 text-sm text-[#245f58]">
              We submitted the registration for <strong>{registeredEmail}</strong>.
              Open the verification email and follow its instructions. Check
              your spam or promotions folder too.
            </p>
            <p className="mt-2 text-sm text-[#245f58]">
              After verification, return here and sign in to continue setting up
              your account.
            </p>
            <Link href="/login" className="btn btn-main mt-4 w-full">
              Go to sign in
            </Link>
          </div>
        ) : (
          <>
            <form
              noValidate
              className="mt-6 space-y-4"
              onSubmit={handleSubmit(submit)}
            >
              <div className="grid gap-4 sm:grid-cols-2">
                {field("first_name", "First name", "text", "given-name")}
                {field("last_name", "Last name", "text", "family-name")}
              </div>

              {field("email", "Email address", "email", "email")}
              {field(
                "phone_number",
                "Phone number",
                "tel",
                "tel",
              )}

              <div>
                <label
                  htmlFor="register-password"
                  className="block text-sm font-semibold text-[#10172a]"
                >
                  Password
                </label>
                <div className="relative mt-1">
                  <input
                    id="register-password"
                    {...register("password")}
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    aria-invalid={Boolean(errors.password)}
                    aria-describedby={
                      errors.password ? "register-password-error" : undefined
                    }
                    className="field pr-20 font-normal"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((current) => !current)}
                    className="absolute inset-y-0 right-3 my-auto text-xs font-bold text-[#4955c2]"
                    aria-label={showPassword ? "Hide password" : "Show password"}
                  >
                    {showPassword ? "Hide" : "Show"}
                  </button>
                </div>
                {errors.password?.message && (
                  <p
                    id="register-password-error"
                    role="alert"
                    className="mt-1 text-xs text-red-700"
                  >
                    {errors.password.message}
                  </p>
                )}
              </div>

              {field(
                "confirm",
                "Confirm password",
                showPassword ? "text" : "password",
                "new-password",
              )}

              <div>
                <label className="flex items-start gap-3 text-sm leading-relaxed text-[#515a70]">
                  <input
                    {...register("terms")}
                    type="checkbox"
                    className="mt-1 size-4 shrink-0 accent-[#4955c2]"
                    aria-invalid={Boolean(errors.terms)}
                  />
                  <span>
                    I agree to the <Link href="/terms" className="font-semibold text-[#4955c2] underline underline-offset-2">Terms of Service</Link> and have read the <Link href="/privacy" className="font-semibold text-[#4955c2] underline underline-offset-2">Privacy Policy</Link>.
                  </span>
                </label>
                {errors.terms?.message && (
                  <p role="alert" className="mt-1 text-xs text-red-700">
                    {errors.terms.message}
                  </p>
                )}
              </div>

              <button
                type="submit"
                disabled={busy}
                className="btn btn-main w-full disabled:cursor-not-allowed disabled:opacity-60"
              >
                {busy ? "Creating your account…" : "Create account"}
              </button>
            </form>

            <div className="my-5 flex items-center gap-3 text-xs text-[#7a8295]">
              <span className="h-px flex-1 bg-[#e2e5ef]" />
              or
              <span className="h-px flex-1 bg-[#e2e5ef]" />
            </div>

            <button
              type="button"
              disabled={busy}
              onClick={continueWithGoogle}
              className="btn btn-alt w-full disabled:cursor-not-allowed disabled:opacity-60"
            >
              {busy ? "Please wait…" : "Continue with Google"}
            </button>
          </>
        )}

        {message && (
          <p
            role="alert"
            aria-live="assertive"
            className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-800"
          >
            {message}
          </p>
        )}

        {!registeredEmail && (
          <p className="mt-6 text-center text-sm text-[#515a70]">
            Already have an account?{" "}
            <Link
              href="/login"
              className="font-bold text-[#4955c2] underline underline-offset-2"
            >
              Sign in
            </Link>
          </p>
        )}
      </section>
    </main>
  );
}
