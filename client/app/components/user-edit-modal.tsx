// import { useSelector } from "react-redux";
import { useEffect, useMemo, useState } from "react";
import ClickAwayListener from "react-click-away-listener";
import { FormProvider, useForm } from "react-hook-form";
import { Input } from "~/components/input";
import { LoadingStatusEnum } from "~/state";
import { clearError } from "~/state/error-slice";
import { useAppDispatch, useAppSelector } from "~/state/hooks";
import { updateUser } from "~/state/session-slice";
import type { RootState } from "~/state/store";
import { getTokenCookie } from "~/utils";
import {
  confirm_update_validation,
  email_update_validation,
  first_name_update_validation,
  last_name_update_validation,
  oldpass_update_validation,
  password_update_validation,
} from "~/utils/input/input-validations";
import log from "~/utils/logger";
import type { Route } from "./+types/user-edit-modal";
import UserEditProfileForm from "./user-edit-profile-form";

const logger = log.getLogger("signup logger");
logger.setLevel(import.meta.env.DEV ? "debug" : "warn");

interface FormValues {
  first_name: string;
  last_name: string;
  email: string;
  oldpass: string;
  password: string;
  confirm: string;
}

function UserEditModal({ setShow }: { setShow: (arg: boolean) => void }) {
  const token = getTokenCookie();
  const loadingState = useAppSelector(
    (state: RootState) => state.sessionSlice.authStatus,
  );
  const currentUser = useAppSelector((state) => state.sessionSlice.currentUser);
  const errors = useAppSelector((state: RootState) => state.errorSlice.errors);
  const dispatch = useAppDispatch();
  const [showProfileEditForm, setShowProfileEditForm] = useState(false);
  const [previewImage, setPreviewImage] = useState<File | undefined>();
  const previewUrl = useMemo(
    () => (previewImage ? URL.createObjectURL(previewImage) : null),
    [previewImage],
  );
  const methods = useForm<FormValues>({
    defaultValues: {
      // first_name: currentUser?.full_name.split(" ")[0],
      // last_name: currentUser?.full_name.split(" ")[1],
      first_name: currentUser?.first_name,
      last_name: currentUser?.last_name,
      email: currentUser?.email,
      oldpass: "",
      password: "",
      confirm: "",
    },
    mode: "onChange",
  });

  const handleSubmitCallback = async (data: FormValues) => {
    if (!currentUser) return;
    if (!token) return;
    try {
      await dispatch(
        updateUser({
          userId: currentUser.id,
          token: token,
          first_name: data.first_name,
          last_name: data.last_name,
          email: data.email,
          oldpass: data.oldpass,
          password: data.password,
          confirm: data.confirm,
        }),
      ).unwrap();
      dispatch(clearError());
      setShow(false);
    } catch (err) {
      logger.error(
        "user-edit-modal: dispatch error while updating user ---> ",
        err,
      );
    }
  };

  const onSubmit = methods.handleSubmit(handleSubmitCallback);
  const oldpass_field = methods.watch("oldpass");
  const pass_field = methods.watch("password");
  const confirm_field = methods.watch("confirm");

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  return (
    <ClickAwayListener
      onClickAway={async () => {
        setShow(false);
      }}
    >
      <div>
        <div className="user-edit-form-container p-10">
          <div className="profile-picture">
            <button
              onClick={() => setShowProfileEditForm(true)}
              className="group relative flex justify-center px-4 cursor-pointer w-36 m-auto"
            >
              {currentUser?.image_file ? (
                <img
                  className="max-w-36 rounded-full transition duration-200 group-hover:blur-sm"
                  src={`/api/v1/static/profile_pics/${currentUser.image_file}`}
                  alt="signed in user profile image."
                />
              ) : (
                <img
                  className="max-w-36 rounded-full transition duration-200 group-hover:blur-sm"
                  src={`/api/v1/static/profile_pics/default.jpg`}
                  alt="signed in user profile image."
                />
              )}
              {previewUrl ? (
                <img
                  src={previewUrl}
                  alt="preview"
                  className="w-36 h-36 pointer-events-none absolute inset-0 flex items-center justify-center
               rounded-full"
                />
              ) : (
                <span
                  className="pointer-events-none absolute inset-0 flex items-center justify-center
               rounded-full bg-black/40 text-white text-3xl font-bold
               opacity-0 transition-opacity duration-200
               group-hover:opacity-100"
                >
                  ✎
                </span>
              )}
            </button>
            <span className="content-center text-center">
              {/* remove truncate class and add whitespace-nowrap you can have both */}
              <p className="w-max text-center mx-auto">
                {currentUser && currentUser.full_name}
              </p>
            </span>
          </div>
          {showProfileEditForm && token && (
            <UserEditProfileForm
              setShow={setShowProfileEditForm}
              token={token}
              setPreview={setPreviewImage}
            />
          )}
          <FormProvider {...methods}>
            <form
              className="user-edit-form w-full mx-auto text-center"
              noValidate
              onSubmit={onSubmit}
            >
              <div className="grid gap-5">
                <Input {...first_name_update_validation} errors={errors} />
                <Input {...last_name_update_validation} errors={errors} />
                <Input {...email_update_validation} errors={errors} />
                <div className="border-2 p-2 dark:border-gray-300 border-gray-800">
                  <Input
                    {...oldpass_update_validation}
                    // validation={{
                    //   ...oldpass_update_validation.validation,
                    //   // re-run this field's validation when password changes
                    //   deps: ["password"],
                    //   validate: (value: string) =>
                    //     !pass_field || !!value || "Old password is required",
                    // }}
                    errors={errors}
                  />
                  <Input
                    {...password_update_validation}
                    // validation={{
                    //   ...password_update_validation.validation,
                    //   // optional: make the password field also reflect a mismatch,
                    //   // so the error shows on both fields instead of only confirm
                    //   validate: (value: string) =>
                    //     !confirm_field ||
                    //     value === confirm_field ||
                    //     "Passwords do not match",
                    // }}
                    errors={errors}
                  />
                  <Input
                    {...confirm_update_validation}
                    // validation={{
                    //   ...confirm_update_validation.validation,
                    //   deps: ["password"],
                    //   validate: (value: string) =>
                    //     !pass_field ||
                    //     (!!value && value === pass_field) ||
                    //     "Passwords do not match",
                    // }}
                    errors={errors}
                  />
                </div>
              </div>
              <div className="submit-button mt-5 mb-5 flex justify-center">
                <button
                  type="submit"
                  className="flex items-center justify-center gap-1 p-2 mr-1 font-semibold w-48 text-center text-white bg-blue-600/50 hover:bg-blue-800/50 cursor-pointer backdrop-blur-lg"
                >
                  {/* <GrMail /> */}
                  {loadingState === LoadingStatusEnum.pending
                    ? "Updating..."
                    : "Update user"}
                </button>
                <button
                  onClick={() => setShow(false)}
                  className="flex items-center justify-center gap-1 p-2 ml-1 font-semibold w-48 text-center text-white bg-red-600/50 hover:bg-red-800/50 cursor-pointer backdrop-blur-lg"
                >
                  Cancel
                </button>
              </div>
            </form>
          </FormProvider>
        </div>
      </div>
    </ClickAwayListener>
  );
}

export default UserEditModal;

// {* formEncType is needed for imageupload *}
