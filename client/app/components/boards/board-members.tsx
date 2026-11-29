import Tooltip from "@mui/material/Tooltip";
import { useEffect, useRef, useState } from "react";
// import {
//   deleteBoardMember,
//   type RecievedBoardsInterface,
// } from "~/state/boardSlice";
import { useAppDispatch, useAppSelector } from "~/state/hooks";
// import type { UserInterface } from "~/state/sessionSlice";
import cs from "classnames";
import type { BoardRecievedInterface, UserRecievedInterface } from "~/state";
import {
  deleteBoardMember,
  getAllBoardMembers,
  resetBoardMembers,
} from "~/state/board-member-slice";
import { randomGradientGenerator } from "~/utils";
import BoardMemberAddButton from "./board-member-add-btn";
import BoardMemberAddForm from "./board-member-add-form";

function BoardMembers({
  token,
  board,
  currentUser,
}: {
  token: string | null;
  board: BoardRecievedInterface;
  currentUser: UserRecievedInterface;
}) {
  const [showFrom, setShowForm] = useState(false);
  const isMember = useRef(false);
  const boardMembers = useAppSelector(
    (state) => state.boardMemberSlice.boardMembers,
  );
  const boardId = useAppSelector((state) => state.boardMemberSlice.boardId);
  const members = boardId === board.id ? boardMembers : [];
  const dispatch = useAppDispatch();

  if (boardMembers.some((member) => member.id === currentUser.id))
    isMember.current = true;

  const handleAddNewMemberClick = () => {
    setShowForm(true);
  };

  const handleCancelAddNewMemberClick = () => {
    setShowForm(false);
  };

  const handleRemoveMember = (
    member_id: number,
    board_id: number,
    token: string,
  ): void => {
    dispatch(
      deleteBoardMember({ boardId: board_id, memberId: member_id, token }),
    );
  };

  useEffect(() => {
    dispatch(resetBoardMembers());
    if (token && board.id != boardId) {
      dispatch(getAllBoardMembers({ boardId: board.id, token: token }));
    }
  }, [board.id, token, dispatch]);

  return (
    <div className="mt-5 sm:mt-10 xl:mt-5">
      <div className="absolute w-full left-0 top-55 right-0 max-w-md mx-auto md:top-25 md:left-auto md:right-0 md:w-200 md:mr-2">
        {showFrom && token && (
          <BoardMemberAddForm
            handleCancelAddNewBoardMemberClick={handleCancelAddNewMemberClick}
            board_id={board.id}
            token={token}
          />
        )}
      </div>
      <div className="board-members-list flex flex-row-reverse md:mr-4">
        {board.user_id === currentUser.id && (
          <div>
            <div
              className={cs(
                "board-member-add-btn-container translate-y-2 content-center w-full",
              )}
            >
              <BoardMemberAddButton
                handleAddNewMemberClick={handleAddNewMemberClick}
              />
            </div>
          </div>
        )}
        <ul className="flex flex-row-reverse relative mr-1">
          {members.map((member) => (
            <div
              className={cs(
                "rounded-full p-1 relative my-2 -mr-7 first:mr-0 shrink-0 hover:z-10",
                randomGradientGenerator(),
              )}
            >
              <div className="rounded-full bg-white dark:bg-gray-900">
                <li key={member.id}>
                  {member.id !== currentUser.id &&
                    currentUser.id === board.user_id &&
                    token && (
                      <button
                        className="absolute top-1 right-1 bg-red-600 rounded-full w-3 h-3 cursor-pointer flex items-center justify-center"
                        onClick={() =>
                          handleRemoveMember(member.id, board.id, token)
                        }
                      >
                        <span className="text-white text-[8px] leading-none">
                          ✕
                        </span>
                      </button>
                    )}
                  <Tooltip describeChild title={member.email}>
                    {member?.image_file ? (
                      <img
                        className="max-w-12 rounded-full"
                        src={`/api/v1/static/profile_pics/${member.image_file}`}
                        alt="signed in user profile image."
                      />
                    ) : (
                      <img
                        className="max-w-12 rounded-full"
                        src={`/api/v1/static/profile_pics/default.jpg`}
                        alt="signed in user profile image."
                      />
                    )}
                  </Tooltip>
                  {/* <p>member.fullname</p> */}
                </li>
              </div>
            </div>
          ))}
        </ul>
      </div>
    </div>
  );
}

export default BoardMembers;
