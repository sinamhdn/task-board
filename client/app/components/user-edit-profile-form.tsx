// import { useSelector } from "react-redux";
import { FormProvider, useForm } from "react-hook-form";
import { Input } from "~/components/input";
import { LoadingStatusEnum } from "~/state";
import { clearError } from "~/state/error-slice";
import { useAppDispatch, useAppSelector } from "~/state/hooks";
import { updateUserProfile } from "~/state/session-slice";
import type { RootState } from "~/state/store";
import { profile_picture_update_validation } from "~/utils/input/input-validations";
import log from "~/utils/logger";
import type { Route } from "./+types/user-edit-profile-form";

const logger = log.getLogger("user-edit-profile-form logger");
logger.setLevel(import.meta.env.DEV ? "debug" : "warn");

interface FormValues {
  profile_picture?: FileList;
}

function UserEditProfileForm({
  token,
  setShow,
  setPreview,
}: {
  token: string;
  setShow: (arg: boolean) => void;
  setPreview: (arg: File | undefined) => void;
}) {
  const loadingState = useAppSelector(
    (state: RootState) => state.sessionSlice.authStatus,
  );
  const currentUser = useAppSelector((state) => state.sessionSlice.currentUser);
  const errors = useAppSelector((state: RootState) => state.errorSlice.errors);
  const dispatch = useAppDispatch();
  const methods = useForm<FormValues>({
    mode: "onChange",
  });

  const handleSubmitCallback = async (data: FormValues) => {
    if (!currentUser) return;
    const avatarFile: File | undefined = data.profile_picture?.[0];
    try {
      await dispatch(
        updateUserProfile({
          userId: currentUser.id,
          token: token,
          avatarFile: avatarFile,
        }),
      ).unwrap();
      dispatch(clearError());
      methods.reset();
      setShow(false);
    } catch (err) {
      logger.error(
        "user-edit-profile-form: dispatch error while updating profile picture ---> ",
        err,
      );
    }
  };

  const selected = methods.watch("profile_picture");
  setPreview(selected?.[0]);

  const onSubmit = methods.handleSubmit(handleSubmitCallback);

  return (
    <div>
      <div className="user-edit-profile-form-container p-10">
        <FormProvider {...methods}>
          <form
            className="user-edit-profile-form w-full mx-auto text-center"
            noValidate
            onSubmit={onSubmit}
          >
            <div>
              <Input {...profile_picture_update_validation} errors={errors} />
            </div>
            <div className="submit-button mt-5 mb-5 flex justify-center">
              <button
                type="submit"
                className="flex items-center justify-center gap-1 p-2 mr-1 font-semibold w-48 text-center text-white bg-blue-600/50 hover:bg-blue-800/50 cursor-pointer backdrop-blur-lg"
              >
                {/* <GrMail /> */}
                {loadingState === LoadingStatusEnum.pending
                  ? "Updating..."
                  : "Update profile"}
              </button>
              <button
                onClick={() => {
                  setShow(false);
                  setPreview(undefined);
                }}
                className="flex items-center justify-center gap-1 p-2 ml-1 font-semibold w-48 text-center text-white bg-red-600/50 hover:bg-red-800/50 cursor-pointer backdrop-blur-lg"
              >
                Cancel
              </button>
            </div>
          </form>
        </FormProvider>
      </div>
    </div>
  );
}

export default UserEditProfileForm;

// {* formEncType is needed for imageupload *}
