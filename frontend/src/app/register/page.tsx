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
