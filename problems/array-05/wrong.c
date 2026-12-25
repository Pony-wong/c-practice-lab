#include <stdio.h>

int main(void) {
    int r, c, seat[20][20];
    int best_row = 0, best = -1;
    scanf("%d %d", &r, &c);
    for (int i = 0; i < r; i++) {
        int people = 0;
        for (int j = 0; j < c; j++) {
            scanf("%d", &seat[i][j]);
            people += seat[i][j];
        }
        if (people >= best) {
            best = people;
            best_row = i;
        }
    }
    printf("%d %d\n", best_row + 1, best);
    return 0;
}
