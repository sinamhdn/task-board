// IMPORTANT EITHER USE INLINE VALIDATIONS OR THIS CONFIG FILE YOU
// IF YOU USE INLINE VALIDATION IT WILL TAKE PREDECENCE TO CONFIG FILE

export const first_name_validation = {
  name: "first_name" as const,
  label: "Fist Name",
  type: "text",
  id: "first_name",
  placeholder: "enter your first name ...",
  validation: {
    required: {
      value: true,
      message: "required",
    },
    maxLength: {
      value: 30,
      message: "30 characters max",
    },
  },
};

export const last_name_validation = {
  name: "last_name" as const,
  label: "Last Name",
  type: "text",
  id: "last_name",
  placeholder: "enter your last name ...",
  validation: {
    required: {
      value: true,
      message: "required",
    },
    maxLength: {
      value: 30,
      message: "30 characters max",
    },
  },
};

export const email_validation = {
  name: "email" as const,
  label: "Email",
  type: "email",
  id: "email",
  placeholder: "enter your email address ...",
  validation: {
    required: {
      value: true,
      message: "required",
    },
    pattern: {
      value:
        /^(([^<>()[\]\\.,;:\s@"]+(\.[^<>()[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,}))$/,
      message: "not valid",
    },
  },
};

export const password_validation = {
  name: "password" as const,
  label: "Password",
  type: "password",
  id: "password",
  placeholder: "type password ...",
  validation: {
    required: {
      value: true,
      message: "required",
    },
    minLength: {
      value: 8,
      message: "min 8 characters",
    },
  },
};

export const confirm_validation = {
  name: "confirm" as const,
  label: "Confirm Password",
  type: "password",
  id: "confirm",
  placeholder: "type password again ...",
  validation: {
    deps: ["password"],
    required: {
      value: true,
      message: "required",
    },
    minLength: {
      value: 8,
      message: "min 8 characters",
    },
    validate: (value: string, form: { password?: string }) =>
      !value || value === form.password || "Passwords do not match",
  },
};

export const first_name_update_validation = {
  name: "first_name" as const,
  label: "Fist Name",
  type: "text",
  id: "first_name",
  placeholder: "enter your first name ...",
  validation: {
    required: {
      value: true,
      message: "required",
    },
    maxLength: {
      value: 30,
      message: "30 characters max",
    },
  },
};

export const last_name_update_validation = {
  name: "last_name" as const,
  label: "Last Name",
  type: "text",
  id: "last_name",
  placeholder: "enter your last name ...",
  validation: {
    required: {
      value: true,
      message: "required",
    },
    maxLength: {
      value: 30,
      message: "30 characters max",
    },
  },
};

export const email_update_validation = {
  name: "email" as const,
  label: "Email",
  type: "email",
  id: "email",
  placeholder: "enter your email address ...",
  validation: {
    required: {
      value: true,
      message: "required",
    },
    pattern: {
      value:
        /^(([^<>()[\]\\.,;:\s@"]+(\.[^<>()[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,}))$/,
      message: "not valid",
    },
  },
};

// shared shape for the cross-field checks
type PasswordFormValues = {
  oldpass?: string;
  password?: string;
  confirm?: string;
};

// "is the user changing their password at all?"
const passwordBlockTouched = (f: PasswordFormValues): boolean =>
  Boolean(f.oldpass || f.password || f.confirm);

export const oldpass_update_validation = {
  name: "oldpass" as const,
  label: "Old Password",
  type: "password",
  id: "oldpass",
  placeholder: "type old password ...",
  validation: {
    deps: ["password", "confirm"], // re-check when the block changes
    validate: {
      // required only once the user has started changing the password
      // we use !!value because if the was a value function would return the value itself so we convert value to a boolean with first ! and then negate it with second !
      requiredWhenChangingPassword: (value: string, form: PasswordFormValues) =>
        !passwordBlockTouched(form) || !!value || "required",
      // intentionally NO minLength — the server decides if this is correct
    },
  },
};

export const password_update_validation = {
  name: "password" as const,
  label: "Password",
  type: "password",
  id: "password",
  placeholder: "type password ...",
  validation: {
    deps: ["oldpass", "confirm"],
    validate: {
      requiredWhenChangingPassword: (value: string, form: PasswordFormValues) =>
        !passwordBlockTouched(form) || !!value || "required",
      minLength: (value: string) =>
        !value || value.length >= 8 || "min 8 characters",
    },
  },
};

export const confirm_update_validation = {
  name: "confirm" as const,
  label: "Confirm Password",
  type: "password",
  id: "confirm",
  placeholder: "type password again ...",
  validation: {
    deps: ["password"], // re-check the match when password changes
    validate: {
      requiredWhenChangingPassword: (value: string, form: PasswordFormValues) =>
        !passwordBlockTouched(form) || !!value || "required",
      minLength: (value: string) =>
        !value || value.length >= 8 || "min 8 characters",
      matchesPassword: (value: string, form: PasswordFormValues) =>
        !value || value === form.password || "passwords do not match",
    },
  },
};

export const profile_picture_update_validation = {
  name: "profile_picture" as const,
  label: "Profile Picture",
  type: "file",
  id: "profile_picture",
  placeholder: "",
  validation: {
    required: { value: true, message: "required" },
    validate: {
      fileSize: (files: FileList) =>
        !files?.[0] || files[0].size <= 5 * 1024 * 1024 || "Max 5MB",
      fileType: (files: FileList) =>
        !files?.[0] ||
        ["image/jpeg", "image/png", "image/webp"].includes(files[0].type) ||
        "JPG / PNG / WebP only",
    },
  },
};

export const desc_validation = {
  name: "description" as const,
  label: "description",
  multiline: true,
  id: "description",
  placeholder: "write description ...",
  validation: {
    required: {
      value: true,
      message: "required",
    },
    maxLength: {
      value: 200,
      message: "200 characters max",
    },
  },
};

export const num_validation = {
  name: "num" as const,
  label: "number",
  type: "number",
  id: "num",
  placeholder: "write a random number",
  validation: {
    required: {
      value: true,
      message: "required",
    },
  },
};

export const board_name_validation = {
  name: "board_name" as const,
  label: "Board name",
  type: "text",
  id: "board_name",
  placeholder: "",
  validation: {
    required: {
      value: false,
      message: "required",
    },
    minLength: { value: 4, message: "Min length is 4" },
  },
};

export const list_name_validation = {
  name: "list_name" as const,
  label: "List name",
  type: "text",
  id: "list_name",
  placeholder: "",
  validation: {
    required: {
      value: false,
      message: "required",
    },
    minLength: { value: 4, message: "Min length is 4" },
  },
};

export const card_name_validation = {
  name: "card_name" as const,
  label: "Card name",
  type: "text",
  id: "card_name",
  placeholder: "",
  validation: {
    required: {
      value: false,
      message: "required",
    },
    minLength: { value: 4, message: "Min length is 4" },
  },
};

export const board_member_email_validation = {
  name: "board_member_email" as const,
  label: "",
  type: "email",
  id: "board_member_email",
  placeholder: "enter email address ...",
  validation: {
    required: {
      value: true,
      message: "required",
    },
    pattern: {
      value:
        /^(([^<>()[\]\\.,;:\s@"]+(\.[^<>()[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,}))$/,
      message: "not valid",
    },
  },
};

export const board_list_name_validation = {
  name: "list_name" as const,
  label: "List title",
  type: "text",
  id: "list_name",
  placeholder: "enter title of the list",
  validation: {
    required: {
      value: true,
      message: "required",
    },
  },
};

export const board_card_name_validation = {
  name: "card_name" as const,
  label: "Card title",
  type: "text",
  id: "card_name",
  placeholder: "enter title of the card",
  validation: {
    required: {
      value: true,
      message: "required",
    },
  },
};

export const board_card_desc_validation = {
  name: "card_desc" as const,
  label: "Card Description",
  type: "text",
  id: "card_desc",
  placeholder: "Whats on your mind?",
  validation: {
    required: {
      value: true,
      message: "required",
    },
  },
};
