class STATUS:
    __START__:bool = True
    __PAUSE__:bool = False
    __CANCEL__:bool = False
    
    def change(status_change:str, value:bool):
        if status_change in super.names:
            setattr(super, status_change, value)

        for flip in super.names:
            if flip not in status_change:
                setattr(super, flip, not value)

Status:STATUS = STATUS()

mdl_patern_path = __file__.replace("__init__.py", "model_partern.ptn.xml")