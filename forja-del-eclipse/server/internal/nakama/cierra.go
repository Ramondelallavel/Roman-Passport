package nakama

import (
	"context"
	"database/sql"

	"github.com/heroiclabs/nakama-common/rtapi"
	"github.com/heroiclabs/nakama-common/runtime"
)

// El juego solo usa una pequeña parte de Nakama. El resto de sus funciones públicas se cierra: así nadie puede
// escribir datos propios, crear partidas sin reglas o cambiar su identidad saltándose las comprobaciones.

func noExiste() error { return runtime.NewError("No disponible", 12) }

type gancho[T any] = func(context.Context, runtime.Logger, *sql.DB, runtime.NakamaModule, *T) (*T, error)

func cierra[T any](err *error, registra func(gancho[T]) error) {
	if *err == nil {
		*err = registra(func(context.Context, runtime.Logger, *sql.DB, runtime.NakamaModule, *T) (*T, error) {
			return nil, noExiste()
		})
	}
}

func (m *Modulo) cierraLoDemas(i runtime.Initializer) error {
	var err error
	// identidad: solo dispositivo y correo, y los cambios pasan por nuestras peticiones
	cierra(&err, i.RegisterBeforeAuthenticateApple)
	cierra(&err, i.RegisterBeforeAuthenticateCustom)
	cierra(&err, i.RegisterBeforeAuthenticateFacebook)
	cierra(&err, i.RegisterBeforeAuthenticateFacebookInstantGame)
	cierra(&err, i.RegisterBeforeAuthenticateGameCenter)
	cierra(&err, i.RegisterBeforeAuthenticateGoogle)
	cierra(&err, i.RegisterBeforeAuthenticateSteam)
	cierra(&err, i.RegisterBeforeAuthenticate)
	cierra(&err, i.RegisterBeforeLinkApple)
	cierra(&err, i.RegisterBeforeLinkCustom)
	cierra(&err, i.RegisterBeforeLinkDevice)
	cierra(&err, i.RegisterBeforeLinkEmail)
	cierra(&err, i.RegisterBeforeLinkFacebook)
	cierra(&err, i.RegisterBeforeLinkFacebookInstantGame)
	cierra(&err, i.RegisterBeforeLinkGameCenter)
	cierra(&err, i.RegisterBeforeLinkGoogle)
	cierra(&err, i.RegisterBeforeLinkSteam)
	cierra(&err, i.RegisterBeforeLink)
	cierra(&err, i.RegisterBeforeUnlinkApple)
	cierra(&err, i.RegisterBeforeUnlinkCustom)
	cierra(&err, i.RegisterBeforeUnlinkDevice)
	cierra(&err, i.RegisterBeforeUnlinkEmail)
	cierra(&err, i.RegisterBeforeUnlinkFacebook)
	cierra(&err, i.RegisterBeforeUnlinkFacebookInstantGame)
	cierra(&err, i.RegisterBeforeUnlinkGameCenter)
	cierra(&err, i.RegisterBeforeUnlinkGoogle)
	cierra(&err, i.RegisterBeforeUnlinkSteam)
	cierra(&err, i.RegisterBeforeUnlink)
	cierra(&err, i.RegisterBeforeUpdateAccount)
	cierra(&err, i.RegisterBeforeGetUsers)
	if err == nil {
		err = i.RegisterBeforeDeleteAccount(func(context.Context, runtime.Logger, *sql.DB, runtime.NakamaModule) error { return noExiste() })
	}
	// amigos: por nuestras peticiones, que aplican límites
	cierra(&err, i.RegisterBeforeAddFriends)
	cierra(&err, i.RegisterBeforeBlockFriends)
	cierra(&err, i.RegisterBeforeDeleteFriends)
	cierra(&err, i.RegisterBeforeImportFacebookFriends)
	cierra(&err, i.RegisterBeforeImportSteamFriends)
	cierra(&err, i.RegisterBeforeListFriendsOfFriends)
	// los gremios son propios
	cierra(&err, i.RegisterBeforeCreateGroup)
	cierra(&err, i.RegisterBeforeUpdateGroup)
	cierra(&err, i.RegisterBeforeDeleteGroup)
	cierra(&err, i.RegisterBeforeJoinGroup)
	cierra(&err, i.RegisterBeforeLeaveGroup)
	cierra(&err, i.RegisterBeforeAddGroupUsers)
	cierra(&err, i.RegisterBeforeBanGroupUsers)
	cierra(&err, i.RegisterBeforeKickGroupUsers)
	cierra(&err, i.RegisterBeforePromoteGroupUsers)
	cierra(&err, i.RegisterBeforeDemoteGroupUsers)
	cierra(&err, i.RegisterBeforeListGroupUsers)
	cierra(&err, i.RegisterBeforeListUserGroups)
	cierra(&err, i.RegisterBeforeListGroups)
	// almacenamiento, clasificaciones, torneos, compras y listados de partidas
	cierra(&err, i.RegisterBeforeListStorageObjects)
	cierra(&err, i.RegisterBeforeReadStorageObjects)
	cierra(&err, i.RegisterBeforeWriteStorageObjects)
	cierra(&err, i.RegisterBeforeDeleteStorageObjects)
	cierra(&err, i.RegisterBeforeWriteLeaderboardRecord)
	cierra(&err, i.RegisterBeforeDeleteLeaderboardRecord)
	cierra(&err, i.RegisterBeforeJoinTournament)
	cierra(&err, i.RegisterBeforeListTournaments)
	cierra(&err, i.RegisterBeforeListTournamentRecords)
	cierra(&err, i.RegisterBeforeListTournamentRecordsAroundOwner)
	cierra(&err, i.RegisterBeforeWriteTournamentRecord)
	cierra(&err, i.RegisterBeforeDeleteTournamentRecord)
	cierra(&err, i.RegisterBeforeListMatches)
	cierra(&err, i.RegisterBeforeListParties)
	cierra(&err, i.RegisterBeforeValidatePurchaseApple)
	cierra(&err, i.RegisterBeforeValidatePurchaseGoogle)
	cierra(&err, i.RegisterBeforeValidatePurchaseHuawei)
	cierra(&err, i.RegisterBeforeValidatePurchaseFacebookInstant)
	cierra(&err, i.RegisterBeforeValidateSubscriptionApple)
	cierra(&err, i.RegisterBeforeValidateSubscriptionGoogle)
	cierra(&err, i.RegisterBeforeListSubscriptions)
	cierra(&err, i.RegisterBeforeGetSubscription)
	// tiempo real: solo nuestras partidas y los canales de chat
	for _, k := range []string{"MatchCreate", "MatchmakerAdd", "MatchmakerRemove", "PartyCreate", "PartyJoin", "PartyLeave", "PartyPromote", "PartyAccept", "PartyRemove", "PartyClose", "PartyUpdate", "PartyJoinRequestList",
		"PartyMatchmakerAdd", "PartyMatchmakerRemove", "PartyDataSend", "StatusFollow", "StatusUnfollow", "StatusUpdate", "ChannelMessageUpdate", "ChannelMessageRemove"} {
		if err == nil {
			err = i.RegisterBeforeRt(k, func(context.Context, runtime.Logger, *sql.DB, runtime.NakamaModule, *rtapi.Envelope) (*rtapi.Envelope, error) {
				return nil, noExiste()
			})
		}
	}
	return err
}
