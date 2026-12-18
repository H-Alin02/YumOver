import alertIcon from "../assets/alert.svg"

const AllergenNotice = () => {
    return (
        <div className="flex items-start gap-2.5 rounded-[14px] border-2 border-terracotta bg-ivory px-3.5 py-3">
            <img src={alertIcon} alt="" className="shrink-0" />
            <p className="text-[13px]">
                <strong className="font-semibold">YumOver non controlla gli allergeni.</strong> Se hai allergie o intolleranze, verifica ogni ingrediente prima di cucinare.
            </p>
        </div>
    )
}

export default AllergenNotice