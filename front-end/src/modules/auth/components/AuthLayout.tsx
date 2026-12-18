"use client";
import { cn } from "@/lib/utils";
import { CenteredContainer } from "@/components/layout/CenteredContainer";
import { Card, CardContent } from "@/components/ui/card";
import { Suspense } from "react";
import AuthSkeleton from "@/modules/auth/components/AuthSkeleton";
import { usePathname } from "next/navigation";

interface AuthLayoutProps extends React.ComponentProps<"div"> {
  imageSrc?: string;
}

export function AuthLayout({
  className,
  children,
  imageSrc,
  ...props
}: AuthLayoutProps) {
  const pathname = usePathname();
  const isRegisterPage = pathname?.includes("/register");
  const isLoginPage = pathname?.includes("/login");
  const resolvedImageSrc =
    imageSrc ||
    (isRegisterPage
      ? "/images/dangky.jpg"
      : isLoginPage
        ? "/images/dangnhap.jpg"
        : "/images/placeholder.svg");
  const imageAlt = isRegisterPage
    ? "Hình ảnh trang đăng ký"
    : isLoginPage
      ? "Hình ảnh trang đăng nhập"
      : "Auth Background";

  return (
    <CenteredContainer>
      <Card
        className={cn(
          "overflow-hidden p-0 animate-in fade-in duration-700",
          className
        )}
        {...props}
      >
        <CardContent className="grid p-0 md:grid-cols-2">
          {/* Cột trái: Nội dung Form */}
          <div className="p-6 md:p-8">
            <Suspense fallback={<AuthSkeleton />} key={pathname}>
              {children}
            </Suspense>
          </div>

          {/* Cột phải: Hình ảnh có thể thay đổi */}
          <div className="bg-muted relative hidden md:block">
            <img
              src={resolvedImageSrc}
              alt={imageAlt}
              className="absolute inset-0 h-full w-full object-cover dark:brightness-[0.8]"
            />
          </div>
        </CardContent>
      </Card>

      {/* Phần chân trang dùng chung cho mọi trang Auth */}
      {/* <FieldDescription className="px-6 text-center mt-4">
        By clicking continue, you agree to our{" "}
        <a href="#" className="underline underline-offset-4">
          Terms of Service
        </a>{" "}
        and{" "}
        <a href="#" className="underline underline-offset-4">
          Privacy Policy
        </a>
        .
      </FieldDescription> */}
    </CenteredContainer>
  );
}
