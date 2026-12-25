#include <stdio.h>

int main(void) {
    int groups, people, score;
    scanf("%d %d", &groups, &people);
    for (int i = 0; i < groups; i++) {
        int sum = 0;
        for (int j = 0; j < people; j++) {
            scanf("%d", &score);
            sum += score;
        }
        printf("%d\n", sum);
    }
    return 0;
}
